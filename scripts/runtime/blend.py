"""Construct portable multi-source blends and standalone Planning dimension mappings."""
from copy import deepcopy
from uuid import UUID


def planning_attribute_mapping(target_visual_id, source_visual_id, measure_id, target_dimensions,
                               *, attribute_dimension, attribute_table, attribute_column):
    """Group source members by their resolved semantic attribute."""
    if not all(isinstance(key, str) and key.strip() for key in (attribute_table, attribute_column)):
        raise ValueError('Resolve the attribute table and column')
    rule = dict(method='attribute', attribute=dict(table=attribute_table, column=attribute_column))
    return _planning_mapping(target_visual_id, source_visual_id, measure_id, target_dimensions,
                             attribute_dimension, rule)


def planning_constant_mapping(target_visual_id, source_visual_id, measure_id, target_dimensions,
                              *, constant_dimension, member):
    """Place the whole forecast on one destination member within each shared slice."""
    if not isinstance(member, str) or not member.strip():
        raise ValueError('Resolve the destination member')
    return _planning_mapping(target_visual_id, source_visual_id, measure_id, target_dimensions,
                             constant_dimension, dict(method='constant', member=member))


def planning_repeat_mapping(target_visual_id, source_visual_id, measure_id, target_dimensions,
                            *, repeat_dimension):
    """Repeat the source value over one destination dimension and match the others."""
    return _planning_mapping(target_visual_id, source_visual_id, measure_id, target_dimensions,
                             repeat_dimension, dict(method='repeat'))


def planning_mapping_table(target_visual_id, source_visual_id, measure_id, target_dimensions,
                           *, mapping_sheet_id, member_dimension, source_match, separator=''):
    """Build a sheet lookup whose returned column is also the destination dimension."""
    UUID(mapping_sheet_id)
    if not isinstance(separator, str):
        raise ValueError('Supply a string separator or leave it empty')
    matches = []
    for match in source_match:
        column = match['mappingColumn']
        dimensions = match['sourceDimensionIds']
        if (not isinstance(column, str) or not column.strip()
                or not isinstance(dimensions, (list, tuple)) or not dimensions
                or not all(isinstance(dim, str) and dim.strip() for dim in dimensions)):
            raise ValueError('Each mapping column needs its ordered source dimension IDs')
        matches.append(dict(mappingColumn=column, sourceDimensionIds=list(dimensions)))
    if not matches:
        raise ValueError('Supply at least one source-to-mapping-sheet column pair')
    lookup = dict(sheetId=mapping_sheet_id, sourceMatch=matches, separator=separator,
                  memberColumn=member_dimension, targetColumn=member_dimension)
    return _planning_mapping(target_visual_id, source_visual_id, measure_id, target_dimensions,
                             member_dimension, dict(method='mappingTable', mapping=lookup))


def _planning_mapping(target_visual_id, source_visual_id, measure_id, target_dimensions,
                      mapped_dimension, member_rule):
    UUID(target_visual_id)
    UUID(source_visual_id)
    if not all(isinstance(key, str) and key.strip()
               for key in (measure_id, mapped_dimension)):
        raise ValueError('Resolve the source measure and destination dimension')
    if isinstance(target_dimensions, str):
        raise ValueError('Supply the target dimensions in visual order')
    dims = list(target_dimensions)
    if (not all(isinstance(dim, str) and dim.strip() for dim in dims)
            or len(dims) != len(set(dims)) or mapped_dimension not in dims):
        raise ValueError('Supply each target dimension once, including the mapped dimension')
    rules = []
    for dim in dims:
        rule = member_rule if dim == mapped_dimension else {'method': 'match'}
        rules.append(dict(targetDimensionId=dim, **rule))
    source = dict(sourceVisualId=source_visual_id, dimensions=rules)
    return dict(targetVisualId=target_visual_id,
                mappings=[dict(measureId=measure_id, measureType='planning', valid=True, sources=[source])])


def planning_blend_from_visuals(name, blend_id, authored, target_visual_id, sources_by_visual,
                                *, order, config_version=1):
    """Resolve source-local measure keys and build rules in destination Rows then Columns order."""
    owners = {owner['visualId']: owner for owner in authored['identities']}
    target = owners[target_visual_id]
    path = f"sheets/{target['sheetId']}/visuals/{target_visual_id}/properties.json"
    assignments = authored['raw'][path]['properties']['pivotAssignments']
    axes = []
    for bucket in ('rows', 'columns'):
        fields = [field for field in assignments if field['bucketId'] == bucket]
        axes.extend(field['id'] for field in sorted(fields, key=lambda f: f.get('order', 0)))
    if len(set(axes)) != len(axes):
        raise ValueError('Each destination dimension needs one rule')

    definitions, mappings = [], []
    for visual, source in sources_by_visual.items():
        owner_measures = owners[visual]['measures']
        keys = source['measures']
        if not isinstance(keys, (list, tuple)) or not keys or not set(keys) <= owner_measures.keys():
            raise ValueError(f'Select measure keys belonging to source visual {visual}')
        selected = {key: owner_measures[key] for key in keys}
        ids = list(selected.values())
        if len(set(ids)) != len(keys) or not all(isinstance(mid, str) and mid for mid in ids):
            raise ValueError(f'Expected distinct string measure IDs for source visual {visual}')
        rules = source['rules']
        if rules.keys() != set(axes):
            raise ValueError(f'Supply one rule for every destination row and column for source visual {visual}')
        dimensions = []
        for axis in axes:
            rule = deepcopy(rules[axis])
            if rule['method'] == 'byMeasure':
                members = rule['measureToMember']
                if members.keys() != selected.keys() or not all(isinstance(m, str) and m.strip() for m in members.values()):
                    raise ValueError(f'Map each selected measure of source visual {visual} to a member')
                rule['measureToMember'] = {selected[key]: members[key] for key in selected}
            rule['targetDimensionId'] = axis
            dimensions.append(rule)
        definitions.append(dict(sourceType='planning', sourceVisualId=visual, measureIds=ids,
                                measureOptions={mid: {'flipSign': False} for mid in ids}))
        mappings.append(dict(sourceVisualId=visual, dimensions=dimensions))
    return _blend_part(name, blend_id, target_visual_id, definitions, mappings, order, config_version)


def planning_blend(name, blend_id, target_visual_id, member_dimension, match_dimensions,
                   sources, *, order, config_version=1):
    """Use resolved visual UUIDs, stable measure IDs and literal target members."""
    shared = list(match_dimensions)
    dimensions = [member_dimension, *shared]
    if isinstance(match_dimensions, str) or not all(isinstance(dim, str) and dim for dim in dimensions):
        raise ValueError('Supply target dimension identities and a sequence of shared dimensions')
    if len(set(dimensions)) != len(dimensions):
        raise ValueError('Each target dimension needs one rule')
    definitions, mappings = [], []
    seen = set()
    for source in sources:
        visual = source['sourceVisualId']
        UUID(visual)
        if visual in seen:
            raise ValueError('Group measures from the same source visual together')
        seen.add(visual)
        members = dict(source['measureToMember'])
        if not members or not all(isinstance(x, str) and x for pair in members.items() for x in pair):
            raise ValueError('Use string source measure IDs and resolved member names')
        definitions.append(dict(sourceType='planning', sourceVisualId=visual,
                                measureIds=list(members),
                                measureOptions={key: {'flipSign': False} for key in members}))
        rules = [dict(targetDimensionId=member_dimension, method='byMeasure', measureToMember=members)]
        rules.extend(dict(targetDimensionId=dim, method='match') for dim in shared)
        mappings.append(dict(sourceVisualId=visual, dimensions=rules))
    return _blend_part(name, blend_id, target_visual_id, definitions, mappings, order, config_version)


def _blend_part(name, blend_id, target_visual_id, definitions, mappings, order, config_version):
    if not name or not isinstance(blend_id, str) or not blend_id.startswith('bm_'):
        raise ValueError('A blend name and stable blend identity are required')
    UUID(target_visual_id)
    if not definitions:
        raise ValueError('At least one Planning source is required')
    definition = dict(blendMeasureId=blend_id, name=name, valueType='number',
                      configVersion=config_version, sources=definitions)
    mapping = dict(measureId=blend_id, measureType='blend', configVersion=config_version,
                   valid=True, sources=mappings)
    part = dict(schemaVersion=1, blendMeasures=[definition],
                dimensionMappings=[dict(targetVisualId=target_visual_id, mappings=[mapping])])
    caption = 'Sum of ' + name
    assignment = dict(aggregationType='sum', bucketId='ameasure', columnName=name,
                      columnType='Column', customName=caption, dataRoleType='Measure',
                      dataType='Double', id=blend_id, isFlatHierarchy=False, name=caption,
                      order=order, sourceId=blend_id, sourceType='BlendMeasure', tableName='Blend Measures')
    return part, assignment
