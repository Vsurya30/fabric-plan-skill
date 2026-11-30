import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))  # runtime/ importable under unittest and pytest
import copy,decimal,os,runpy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from runtime.codec import load,pack,save,unpack
from runtime.authoring_flow import contains, require_import_contract, verify_authored
from runtime.planning_presentation import build_application
from runtime.transport import Client,HttpError
from runtime.input_factories import input_create
from runtime.workflow import provision

ROOT=Path(__file__).resolve().parents[1]

class AuthoringFlowTests(unittest.TestCase):
    def setUp(self):
        self.model=load(ROOT/'assets/fixtures/model.json')
        self.spec=load(ROOT/'assets/examples/conditional-formatting/application.json')
        self.b=build_application(self.model,self.spec)

    def test_complete_base_retains_inputs_formulas_and_cf(self):
        result=require_import_contract(self.spec,self.b)
        self.assertEqual(result['conditionalFormattingRules'],7)
        self.assertEqual(result['measures'],sum(len(s['measures']) for s in self.spec['sheets']))
        self.assertEqual(self.b['buildRequest'],self.spec)
        self.b['buildRequest']['name']='Changed copy'
        self.assertNotEqual(self.b['buildRequest']['name'],self.spec['name'])

    def test_reference_only_detour_fails_against_original_request(self):
        stripped=copy.deepcopy(self.spec)
        for sheet in stripped['sheets']:
            sheet['measures']=[m for m in sheet['measures'] if m['kind']=='Native']
            sheet['conditionalFormatting']=[]
        other=build_application(self.model,stripped)
        with self.assertRaisesRegex(ValueError,'IMPORT_CONTRACT'):require_import_contract(self.spec,other)
        # A business request that really is reference-only is not forbidden.
        self.assertEqual(require_import_contract(stripped,other)['status'],'passed')

    def test_removed_input_or_formula_and_cf_cannot_pass_candidate_gate(self):
        for remove in ('DataInput','Formula','CF','registry'):
            candidate=copy.deepcopy(self.b['raw']);identity=self.b['identities'][0]
            prefix=f"sheets/{identity['sheetId']}/visuals/{identity['visualId']}/"
            vs=candidate[prefix+'properties.json']['properties']['visualState']
            if remove=='CF':vs.pop('cfProps')
            elif remove=='registry':vs['manage_measures']=[]
            else:
                data=candidate[prefix+'dataInput.json']
                data['columns']=[r for r in data['columns'] if remove not in r['columnMeta']['measure_type']]
            with self.subTest(remove=remove),self.assertRaisesRegex(ValueError,'IMPORT_CONTRACT'):
                require_import_contract(self.spec,self.b,candidate)

    def test_formula_changed_to_zero_fails(self):
        candidate=copy.deepcopy(self.b);changed=False
        for path,data in candidate['raw'].items():
            if not path.endswith('/dataInput.json'):continue
            for record in data['columns']:
                kind=record['columnMeta']['measure_type']
                if 'Formula' in kind:kind['Formula']['formula']='0';changed=True
        self.assertTrue(changed)
        with self.assertRaisesRegex(ValueError,'changed formula'):require_import_contract(self.spec,candidate)

    def test_typed_metadata_does_not_silently_become_number(self):
        for metadata in ({'typed':{'kind':'LongText'}},{'inputKind':'LongText'}):
            spec=copy.deepcopy(self.spec)
            spec['sheets'][0]['measures'].append({'key':'comment','kind':'DataInput','label':'Reason',**metadata})
            with self.assertRaisesRegex(ValueError,'UNSUPPORTED_BASE_INPUT'):build_application(self.model,spec)

    def test_forecast_and_its_formula_stay_in_base_even_with_separate_commentary(self):
        sample=runpy.run_path(str(ROOT/'assets/examples/forecast-time-intelligence/build.py'))['sample']
        model,spec,_,_,_,_,commentary=sample()
        built=build_application(model,spec)
        self.assertEqual(require_import_contract(spec,built)['measures'],3)
        self.assertEqual(commentary['columnMeta']['data_type'],'Text')
        i=built['identities'][0];path=f"sheets/{i['sheetId']}/visuals/{i['visualId']}/dataInput.json"
        built['raw'][path]['columns']=[r for r in built['raw'][path]['columns'] if 'Forecast' not in r['columnMeta']['measure_type']]
        with self.assertRaisesRegex(ValueError,'IMPORT_CONTRACT'):require_import_contract(spec,built)

    def test_discovery_prominently_routes_observed_failures_and_business_request(self):
        from runtime.discovery import discover
        for query in ('reference-only import','stripped inputs','findPaginatedRows','expected flow','planning grid validation'):
            self.assertIn('VERIFIED-AUTHORING-FLOW',[m['id'] for m in discover(query)['modules'][:3]],query)

    def test_incomplete_scope_has_no_live_create_or_reduced_import(self):
        spec=copy.deepcopy(self.spec)
        spec['sheets'][0]['measures'].append({'key':'comment','kind':'DataInput','inputKind':'LongText','label':'Reason'})
        with tempfile.TemporaryDirectory() as run,patch('runtime.workflow.Client') as client:
            result=provision({'name':spec['name']},self.model,spec,run)
            client.assert_not_called()
            self.assertEqual(result['mutation'],'none');self.assertFalse(result['originalScopeComplete'])
            self.assertTrue(Path(run,'scope-coverage.json').exists())

    def test_auth_failure_is_not_repository_failure(self):
        for status in (401,403):
            error=HttpError(status,{'message':"Cannot read properties of undefined (reading 'findOne')"})
            self.assertEqual(error.category,'authentication')

    def test_repository_create_failure_is_not_replayed(self):
        calls=[]
        def adapter(*args):
            calls.append(args[0]);return {'status':400,'headers':{},'body':{'message':"Cannot read properties of undefined (reading 'findOne')"}}
        with tempfile.TemporaryDirectory() as run,patch.dict(os.environ,{'FLOW_TEST_TOKEN':'synthetic-credential'}):
            client=Client('https://api.fabric.microsoft.com/v1','FLOW_TEST_TOKEN',journal=run,adapter=adapter)
            for _ in range(2):
                with self.assertRaises(HttpError) as error:client.request('POST','/workspaces/w/plans',{},label='same-request')
                self.assertEqual(error.exception.status,400)
            self.assertEqual(calls,['POST'])

class SavedExportReadbackTests(unittest.TestCase):
    def setUp(self):
        self.authored=build_application(self.model(),load(ROOT/'assets/examples/conditional-formatting/application.json'))['raw']
        first=self.authored['definition.json']['sheets'][0]
        self.sheet=first['recordGuid']
        self.visual=first['workloadItemEntityVisuals'][0]['visualId']
        self.sheet_part='sheets/%s/sheet.json'%self.sheet
        self.data_part='sheets/%s/visuals/%s/dataInput.json'%(self.sheet,self.visual)

    @staticmethod
    def model():
        return load(ROOT/'assets/fixtures/model.json')

    def saved(self):
        return copy.deepcopy(self.authored)

    def test_own_codec_round_trip_reads_back_as_authored(self):
        self.assertEqual(verify_authored(unpack(pack(self.authored)),self.authored)['status'],
            'passed-authored-fields')

    def test_values_the_service_added_are_not_a_failure(self):
        saved=self.saved()
        saved['definition.json']['sheets'][0]['serviceOnlyExtension']={'nested':True}
        saved[self.sheet_part]['properties']['runtimePaneHints']=['added']
        saved[self.data_part]['columns'][0]['editorDefaults']={'mode':'read'}
        self.assertEqual(verify_authored(saved,self.authored)['status'],'passed-authored-fields')

    def test_dropped_sheet_part_record_or_field_is_reported(self):
        def drop(remove):
            def mutate(saved):
                remove(saved);return saved
            return mutate
        for label,remove in (
            ('missing authored part',lambda s:s.pop(self.sheet_part)),
            ('missing authored sheet',lambda s:s['definition.json']['sheets'].pop(0)),
            ('missing input record',lambda s:s[self.data_part]['columns'].pop(0)),
            ('READBACK missing',lambda s:s[self.sheet_part]['properties'].pop('canvasStyle')),
        ):
            with self.subTest(finding=label),self.assertRaisesRegex(ValueError,label):
                verify_authored(drop(remove)(self.saved()),self.authored)

    def test_visual_inventory_matches_by_identity_not_position(self):
        reordered=self.saved()
        for sheet in reordered['definition.json']['sheets']:
            sheet['workloadItemEntityVisuals'].reverse()
        self.assertEqual(verify_authored(reordered,self.authored)['status'],'passed-authored-fields')
        extra=self.saved()
        declared=extra['definition.json']['sheets'][0]['workloadItemEntityVisuals']
        declared.append(dict(declared[0],visualId='00000000-0000-4000-8000-000000000001'))
        with self.assertRaisesRegex(ValueError,'visual identity inventory'):
            verify_authored(extra,self.authored)
        restyled=self.saved()
        for sheet in restyled['definition.json']['sheets']:
            for member in sheet['workloadItemEntityVisuals']:member['visualType']='Other'
        with self.assertRaisesRegex(ValueError,'READBACK value'):verify_authored(restyled,self.authored)

    def test_reactive_properties_stay_with_the_dashboard_phase(self):
        saved=self.saved()
        saved[self.sheet_part]['properties']['reactiveVisualProperties']=[{'visualId':'runtime-resolved'}]
        self.assertEqual(verify_authored(saved,self.authored)['status'],'passed-authored-fields')
        saved[self.sheet_part]['properties']['canvasStyle']['dimension']['type']='preset'
        with self.assertRaisesRegex(ValueError,'READBACK value'):verify_authored(saved,self.authored)

    def test_duplicate_exported_identity_is_rejected(self):
        sheets=self.saved();sheets['definition.json']['sheets'].append(dict(sheets['definition.json']['sheets'][0]))
        with self.assertRaisesRegex(ValueError,'duplicate exported sheet identity'):
            verify_authored(sheets,self.authored)
        records=self.saved();columns=records[self.data_part]['columns'];columns.append(dict(columns[0]))
        with self.assertRaisesRegex(ValueError,'duplicate exported input identity'):
            verify_authored(records,self.authored)

    def test_contains_keeps_type_and_position_boundaries(self):
        for actual,expected,label in (
            ({'a':1,'b':2},{'a':1,'c':3},'READBACK missing'),
            (7,{'a':1},'READBACK shape'),
            ([1,2],[1,2,3],'READBACK list'),
            ([{'a':1},{'a':2}],[{'a':1}],'READBACK list'),
            (True,1,'READBACK Boolean'),
            (1,True,'READBACK Boolean'),
            ('7',7,'READBACK value'),
            (5,7,'READBACK number'),
            (decimal.Decimal('0.1'),0.2,'READBACK number'),
        ):
            with self.subTest(finding=label),self.assertRaisesRegex(ValueError,label):
                contains(actual,expected)
        contains({'a':decimal.Decimal('2.5'),'x':{'added':1}},{'a':2.5})
        contains({'a':decimal.Decimal('0.1')},{'a':0.1})
        contains({'a':0.1},{'a':decimal.Decimal('0.1')})
        contains([{'a':1,'z':0}],[{'a':1}])
        contains({'flag':False},{'flag':False})

    def test_readback_evidence_is_static_coverage(self):
        result=verify_authored(self.saved(),self.authored)
        self.assertEqual(result['runtime'],'not-run')
        self.assertEqual(result['sheets'],len(self.authored['definition.json']['sheets']))
        self.assertEqual(result['parts'],len(self.authored)-1)
        self.assertEqual(result['visuals'],sum(len(s.get('workloadItemEntityVisuals',[]))
            for s in self.authored['definition.json']['sheets']))


if __name__=='__main__':unittest.main()
