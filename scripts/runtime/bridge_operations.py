"""InfoBridge operation-specific construction, learned from video + fresh API reads.

Pure constructors: no old report, network, file upload, refresh or database mutation.
Output catalogs/IDs are supplied explicitly, then reconciled with destination readback.
Portable source type names are NOT native source enums or transformation step codes.
"""
import copy,re
from .construct import guid
from .bridge import Query,GROUPS,catalog_meta,field_family,append_check

TOKEN=re.compile(r'\{\{query_id:([^}]+)\}\}')
DERIVED={'APPEND':(140,'Append Query'),'MERGE':(150,'Merge Query'),'JOIN':(230,'Join Query'),'SQL_SOURCE':(10,'Query from SQL')}

def name(f):return f.get('alias') or f['name']
def projected_signature(query,*,measures=False):
    groups=('dimensions','columns')+ (('measures',) if measures else ())
    return [(g,name(f),field_family(f)) for g in groups for f in query['meta'].get(GROUPS[g],[])]
def append_compatibility(inputs,*,allow_measure_union=False):
    """General Append contract. Financial contributions use stricter append_check.

    A union of optional measures is an observed export shape, not permission to treat missing
    financial contributions as zero. Return missing-measure names for explicit policy.
    """
    if len(inputs)<2:raise ValueError('Append needs at least two queries')
    expected=projected_signature(inputs[0]);measure_types={};missing={}
    for q in inputs:
        if projected_signature(q)!=expected:raise ValueError('Normalize dimension names, order, roles and types before append')
        for f in q['meta'].get('selectedMeasures',[]):
            n=name(f);t=field_family(f)
            if n in measure_types and measure_types[n]!=t:raise ValueError('Incompatible measure type: '+n)
            measure_types[n]=t
    for q in inputs:
        absent=sorted(set(measure_types)-{name(f) for f in q['meta'].get('selectedMeasures',[])})
        if absent and not allow_measure_union:raise ValueError('Measure union requires explicit opt-in')
        missing[q['queryId']]=absent
    return {'dimensions':expected,'measures':measure_types,'missingMeasures':missing}

def query_references(kind,meta):
    refs=meta.get('queries',[])
    if not isinstance(refs,list):raise ValueError('queries must be an array')
    if kind in ('APPEND','SQL_SOURCE'):
        if any(not isinstance(x,(str,int)) or isinstance(x,bool) for x in refs):raise ValueError('Scalar query references required')
        ids=[str(x) for x in refs]
    elif kind=='MERGE':
        if any(not isinstance(x,dict) or 'id' not in x or not isinstance(x.get('sourceMeasures'),list) for x in refs):raise ValueError('Merge needs per-query sourceMeasures')
        ids=[str(x['id']) for x in refs]
    elif kind=='JOIN':
        if any(not isinstance(x,dict) or 'sourceId' not in x or not isinstance(x.get('joinColumnName'),list) for x in refs):raise ValueError('Join needs query IDs and join columns')
        ids=[str(x['sourceId']) for x in refs]
    else:return []
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate query dependency')
    if kind=='SQL_SOURCE' and set(TOKEN.findall(meta.get('sql','')))!=set(ids):raise ValueError('SQL tokens and metadata query references differ; resolve current numeric IDs before reconstruction')
    return ids

def _derived(kind,title,inputs,catalog,config,*,source_id=None,query_id=None):
    if not inputs or len({q['queryId'] for q in inputs})!=len(inputs):raise ValueError('Unique upstream queries required')
    sid=source_id or guid(); code,label=DERIVED[kind]
    q=Query(title,sid,catalog,kind=kind,query_id=query_id).step(code,label,{})
    q.record['meta'].update(copy.deepcopy(config))
    if set(query_references(kind,q.record['meta']))!={x['queryId'] for x in inputs}:raise ValueError('Dependency and metadata mismatch')
    source={'sourceGuid':sid,'name':title,'type':kind,'visualId':None,'meta':copy.deepcopy(q.record['meta']),'queries':[q.record]}
    edges=[{'linkedQueryGuid':guid(),'queryId':x['queryId'],'sourceId':sid,'visualId':x.get('visualId')} for x in inputs]
    return source,edges

def append_queries(title,inputs,catalog,*,allow_measure_union=False,financial=False,**ids):
    contract=append_compatibility(inputs,allow_measure_union=allow_measure_union)
    if financial:append_check(inputs)
    temp={'meta':catalog_meta(catalog)}
    if projected_signature(temp)!=contract['dimensions']:raise ValueError('Append output dimensions differ from inputs')
    if {name(f):field_family(f) for f in temp['meta']['selectedMeasures']}!=contract['measures']:raise ValueError('Append output measure union mismatch')
    return _derived('APPEND',title,inputs,catalog,{'queries':[q['queryId'] for q in inputs]},**ids)

def merge_queries(title,inputs,selected_measures,catalog,**ids):
    """Add matching measures at matching grain. selected_measures maps Q ID to
    real selector descriptors {id,name,alias,aggregationType}; preserve native IDs.
    """
    if len(inputs)<2:raise ValueError('Merge needs two inputs')
    dims=projected_signature(inputs[0]);selection=[];expected=None
    for q in inputs:
        if projected_signature(q)!=dims:raise ValueError('Merge input grain mismatch')
        fields=selected_measures.get(q['queryId'],[])
        if not fields or any(not {'id','name','alias','aggregationType'}<=f.keys() for f in fields):raise ValueError('Complete current merge selector fields required')
        by_name={name(f):f for f in q['meta']['selectedMeasures']}
        if len({name(f) for f in fields})!=len(fields) or any(name(f) not in by_name or f['aggregationType']!='sum' for f in fields):raise ValueError('Merge sample supports explicit sum over existing distinct measures')
        sig=[(name(f),field_family(by_name[name(f)])) for f in fields]
        if any(t!='number' for _,t in sig) or (expected is not None and sig!=expected):raise ValueError('Merge measure names/order/types must match')
        expected=sig;selection.append({'id':q['queryId'],'sourceMeasures':copy.deepcopy(fields)})
    output={'meta':catalog_meta(catalog)}
    if projected_signature(output)!=dims or [(name(f),field_family(f)) for f in output['meta']['selectedMeasures']]!=expected:raise ValueError('Merge output contract mismatch')
    return _derived('MERGE',title,inputs,catalog,{'queries':selection},**ids)

def join_queries(title,left,right,left_keys,right_keys,catalog,*,join_type='LEFT_OUTER',**ids):
    if join_type!='LEFT_OUTER':raise ValueError('This observed constructor supports LEFT_OUTER only')
    if not left_keys or len(left_keys)!=len(right_keys) or len(set(left_keys))!=len(left_keys) or len(set(right_keys))!=len(right_keys):raise ValueError('Ordered join keys required')
    def fields(q):return {name(f):f for k in GROUPS.values() for f in q['meta'].get(k,[])}
    lf,rf=fields(left),fields(right)
    for a,b in zip(left_keys,right_keys):
        if a not in lf or b not in rf or field_family(lf[a])!=field_family(rf[b]):raise ValueError('Join key missing or type mismatch')
    refs=[{'sourceId':left['queryId'],'sourceName':left['name'],'joinColumnName':list(left_keys),'isBaseQuery':True},
          {'sourceId':right['queryId'],'sourceName':right['name'],'joinColumnName':list(right_keys)}]
    return _derived('JOIN',title,[left,right],catalog,{'joinType':join_type,'queries':refs},**ids)

def sql_source(title,inputs,sql,catalog,**ids):
    if not isinstance(sql,str) or not sql.strip() or not TOKEN.findall(sql):raise ValueError('SQL must explicitly reference upstream query tokens')
    # SQL is supplied, not generated from unescaped arbitrary user data. This is
    # the InfoBridge query engine, not an external SQL database write endpoint.
    return _derived('SQL_SOURCE',title,inputs,catalog,{'queries':[q['queryId'] for q in inputs],'sql':sql},**ids)

def editable_source(title,visual_id,catalog,*,destination_id,mde_source_id,table_name,source_id=None,query_id=None):
    if any(not isinstance(x,str) or not x for x in (visual_id,destination_id,mde_source_id,table_name)):raise ValueError('Resolved PowerTable identities required')
    sid=source_id or guid();q=Query(title,sid,catalog,visual_id=visual_id,kind='EDITABLE',query_id=query_id).load_planning()
    meta=copy.deepcopy(q.record['meta']);meta['source']={'infoBridgeSourceType':220,'editable':{'mdeDestinationId':destination_id,'mdeSourceId':mde_source_id,'mdeTableName':table_name,'mdeVisualId':visual_id,'mdeSuperfilter':None}}
    # Source metadata owns connection details; query metadata owns its catalog.
    return {'sourceGuid':sid,'name':title,'type':'EDITABLE','visualId':visual_id,'meta':meta,'queries':[q.record]}


def construct_query(name,source_id,catalog,steps,*,visual_id=None,kind='PLANNING',query_id=None,semantics=None,owner_columns=None,identity_mode='portable'):
    """Agent-built query spec; no eval or arbitrary method dispatch."""
    if kind not in ('PLANNING','EDITABLE'):raise ValueError('Derived sources use their dedicated factories')
    q=Query(name,source_id,catalog,visual_id=visual_id,kind=kind,query_id=query_id,owner_columns=owner_columns,identity_mode=identity_mode).load_planning()
    allowed={'pivot','add','remove','filter_equals','find_replace','rename'}
    for step in steps:
        if set(step)!={'operation','arguments'} or step['operation'] not in allowed:raise ValueError('Unsupported transformation; retain independent modules')
        getattr(q,step['operation'])(**step['arguments'])
    return q.result(semantics or {})

