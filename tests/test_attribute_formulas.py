import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))  # runtime/ importable under unittest and pytest
import unittest
from pathlib import Path
from uuid import UUID

from runtime.attribute_formulas import attribute_ref
from runtime.codec import load
from runtime.construct import planning
class AttributeFormulaTests(unittest.TestCase):
    def test_visible_or_hidden_formula_drives_format_and_input_on_another_measure(self):
        model = load(Path(__file__).resolve().parents[1] / 'assets/fixtures/model.json')
        rows = ['Product[Product]', 'Region[Region]']
        attributes = []
        for index, (owner, table, column) in enumerate(zip(rows, ['Product', 'Region'], ['Brand', 'Country']), 1):
            field = f'{table}[{column}]'
            model['fields'].append(dict(id=field, tableName=table, columnName=column, columnType='Column', dataType='String'))
            attributes.append(dict(id=str(UUID(int=index)), owner=owner, field=field))
        brand, country = [attribute_ref(item['id']) for item in attributes]
        formula = f'IF(AND({brand} == "Core", {country} == "Canada"), 1, 0)'
        for visible in (True, False):
            with self.subTest(visible=visible):
                from runtime.identity import Registry
                spec = dict(name='Discounts', rows=rows, columns=[], attributes=attributes, measures=[
                    dict(key='eligible', label='Eligible', kind='Formula', formula=formula, visible=visible),
                    dict(key='override', label='Discount override', kind='DataInput',
                         allow_input=dict(BasedOnFormula='${eligible} == 1'))],
                    conditionalFormatting=[dict(id='eligibility', label='Eligible row', target='override',
                        test='eligible', operator='==', threshold=1, rowScope='child', columnScope='both',
                        excludeRowTotal=True, excludeColumnTotal=False, appearance=dict(textColor='#176B62'))])
                _, raw, owner = planning(model, spec, Registry())
                prefix = f"sheets/{owner['sheetId']}/visuals/{owner['visualId']}/"
                props = raw[prefix+'properties.json']['properties']
                state = props['visualState']
                self.assertEqual(props['attributeColumns'], state['attributes'])
                self.assertEqual([i['attribute']['column'] for i in props['attributeColumns']['items']], ['Brand', 'Country'])
                helper, target = [owner['measures'][key] for key in ('eligible','override')]
                records = {c['measureGuid']: c['columnMeta']['measure_type'] for c in raw[prefix+'dataInput.json']['columns']}
                self.assertEqual(records[helper]['Formula']['formula'], formula)
                self.assertEqual(records[target]['DataInput']['allow_input'], dict(BasedOnFormula=f'M_{helper} == 1'))
                self.assertEqual(next(m['visible'] for m in state['manage_measures'] if m['id'] == helper), visible)
                rule, = state['jet_cfProps']['rules']
                self.assertEqual((rule['basedOn'],rule['highlightedMeasure']), (helper,target))

    def test_registration_identity_owner_and_field_are_required(self):
        from runtime.attribute_formulas import attribute_items
        model = load(Path(__file__).resolve().parents[1] / 'assets/fixtures/model.json')
        rows = ['Product[Product]', 'Region[Region]']
        model['fields'].append(dict(id='Product[Brand]', tableName='Product', columnName='Brand',
                                    columnType='Column', dataType='String'))
        good = dict(id=str(UUID(int=1)), owner=rows[0], field='Product[Brand]')
        self.assertEqual(attribute_items(model, dict(rows=rows, columns=[], attributes=[good])),
                         {'items': [dict(id=good['id'], owner=dict(table='Product', column='Product'),
                                         attribute=dict(table='Product', column='Brand'))]})
        for attributes, fragment in [
            ([good, dict(good, id=str(UUID(int=1)))], 'Duplicate attribute registration'),
            ([dict(good, owner='Calendar[Year]')], 'Resolve the attribute owner'),
            ([dict(good, field='Product[Missing]')], 'Resolve the attribute owner'),
        ]:
            with self.subTest(fragment=fragment):
                with self.assertRaisesRegex(ValueError, fragment):
                    attribute_items(model, dict(rows=rows, columns=[], attributes=attributes))

    def test_operand_text_is_the_unsigned_hash_of_the_registration_id(self):
        from runtime.attribute_formulas import attribute_ref as ref
        from runtime.identity import xxh3
        identifier = str(UUID(int=7))
        self.assertEqual(ref(identifier), 'Attr_' + str(xxh3(identifier)))
        with self.assertRaises(ValueError):
            ref('not-a-uuid')
