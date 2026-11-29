"""Chart data-label styling, written to the chart store slice the format panel writes."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))  # runtime/ importable under unittest and pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'tests'))  # reuse the offline dashboard example
import unittest
from pathlib import Path
from runtime.chart_styling import DATALABELS, apply_chart_style, data_labels, merge_styles
from runtime.construct import build
from runtime.ibcs_charts import chart_theme, describe, recipe_chart
from runtime.identity import Registry
from runtime.intelligence import card, chart, column_chart
from runtime.codec import load
from test_context_intelligence import example

ROOT = Path(__file__).resolve().parents[1]
STYLE = {'dataLabels': {'all': {'show': True, 'fontSize': 10},
                        'measures': {'Units': {'bold': True, 'position': 'outside'}}}}
NO_SWITCH_FREE_CHANNEL = ({'aiSchema': True}, {'theme': 'ibcs'}, {'background': '#fafafa'},
                          {'font': {'size': 12}})


def props(visual_type=50):
    return {'visualType': visual_type, 'visualState': {}}


def waterfall_props():
    """One Waterfall Sheet chart as exported: AC and PY buckets, commonSettings left at its default."""
    return {'visualType': 50, 'chartType': 'COLUMN_WATERFALL_VERTICAL',
            'visualState': {'chartType': 'COLUMN_WATERFALL_VERTICAL', 'reportMode': True},
            'pivotAssignments': [
                {'bucketId': 'axis', 'dataRoleType': 'Grouping', 'name': 'Product', 'id': 'financials[Product]'},
                {'bucketId': 'AC', 'dataRoleType': 'Measure', 'name': ' Sales', 'customName': 'Sales'},
                {'bucketId': 'PY', 'dataRoleType': 'Measure', 'name': 'Gross Sales', 'customName': 'Gross Sales'}]}


def saved_labels(p):
    """The data-label slice as the chart store reads it off the saved definition."""
    from runtime.codec import loads
    value = p['visualState'].get(DATALABELS)
    return loads(value) if isinstance(value, str) else value


class StyleKeys(unittest.TestCase):
    def test_options_without_a_switch_free_channel_are_refused(self):
        for style in NO_SWITCH_FREE_CHANNEL:
            with self.subTest(style=style):
                with self.assertRaisesRegex(ValueError, 'Unconsumed chart style options.*dataLabels'):
                    apply_chart_style(waterfall_props(), {**style, 'dataLabels': {'all': {'show': True}}})

    def test_variance_labels_are_refused(self):
        with self.assertRaisesRegex(ValueError, 'no section variance'):
            apply_chart_style(waterfall_props(), {'dataLabels': {'variance': {'show': True}}})

    def test_a_style_that_sets_nothing_is_refused(self):
        for empty in ({}, {'dataLabels': {}}):
            with self.subTest(style=empty):
                with self.assertRaisesRegex(ValueError, 'sets nothing'):
                    apply_chart_style(waterfall_props(), empty)

    def test_a_style_that_is_not_an_object_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'takes dataLabels'):
            apply_chart_style(waterfall_props(), ['dataLabels'])

    def test_labels_are_saved_only_inside_visual_state(self):
        p = apply_chart_style(waterfall_props(), STYLE | {'dataLabels': {'measures': {'Sales': {'bold': True}}}})
        self.assertEqual(set(p) - set(waterfall_props()), set())
        self.assertIn(DATALABELS, p['visualState'])
        self.assertIsNone(data_labels(props()))

    def test_only_an_analytics_plus_chart_carries_chart_style(self):
        for visual_type in (25, 203):
            with self.subTest(visualType=visual_type):
                with self.assertRaisesRegex(ValueError, 'visualType 50'):
                    apply_chart_style(props(visual_type), STYLE)

    def test_a_later_style_replaces_only_the_options_it_names(self):
        page = {'dataLabels': {'all': {'fontSize': 10, 'bold': False}}}
        chart_specific = {'dataLabels': {'all': {'bold': True}, 'measures': {'Units': {'color': 'red'}}}}
        self.assertEqual(merge_styles(page, chart_specific),
                         {'dataLabels': {'all': {'fontSize': 10, 'bold': True}, 'measures': {'Units': {'color': 'red'}}}})
        self.assertEqual(page['dataLabels']['all'], {'fontSize': 10, 'bold': False})


class StoreSliceDataLabels(unittest.TestCase):
    """Data labels written where the format panel writes them, so no feature switch is needed."""

    def test_labels_land_in_the_chart_store_slice_not_the_ai_channel(self):
        p = apply_chart_style(waterfall_props(), {'dataLabels': {'all': {
            'bold': True, 'color': 'red', 'background': 'green'}}})
        saved = saved_labels(p)
        for key in ('default', ' Sales', 'Gross Sales'):
            entry = saved['labelStyle'][key]
            self.assertEqual(entry['fontStyle'], {'isBold': True})
            self.assertEqual(entry['fontColor'], 'red')
            self.assertFalse(entry['contrastColor'])
            self.assertEqual(entry['background'], 'green')
            self.assertTrue(entry['showBackgroundColor'])

    def test_the_store_keys_labels_by_measure_name_and_alongside_the_bucket(self):
        """savePropertyAgainstRole is false in this product build, so AC/PY alone are dead keys.

        A key absent from the built default labelStyle is dropped on load, which is how a role-only
        write saves cleanly and renders as nothing. The field name is what the renderer reads here;
        the bucket rides along for builds that key by role, and is inert where they do not.
        """
        p = apply_chart_style(waterfall_props(), {'dataLabels': {'all': {'bold': True}}})
        saved = saved_labels(p)['labelStyle']
        for key in ('default', ' Sales', 'Gross Sales', 'AC', 'PY'):
            self.assertIn(key, saved)
        self.assertEqual(saved['AC'], saved[' Sales'])
        self.assertEqual(saved['PY'], saved['Gross Sales'])

    def test_the_measure_field_name_is_used_exactly_as_the_model_spells_it(self):
        """The rendered key is the measure's fieldName (' Sales', leading space), not its display label."""
        p = apply_chart_style(waterfall_props(), {'dataLabels': {'measures': {'Sales': {'bold': True}}}})
        self.assertEqual(sorted(saved_labels(p)['labelStyle']),
                         [' Sales', ' Sales_TOTAL', 'AC', 'AC_TOTAL'])

    def test_the_slice_is_a_stringified_value_like_the_other_sections(self):
        p = apply_chart_style(waterfall_props(), {'dataLabels': {'all': {'bold': True}}})
        self.assertIsInstance(p['visualState'][DATALABELS], str)

    def test_a_measure_is_addressed_by_the_name_the_chart_shows(self):
        p = apply_chart_style(waterfall_props(), {'dataLabels': {'measures': {'Sales': {'bold': True}}}})
        self.assertIn(' Sales', saved_labels(p)['labelStyle'])

    def test_a_measure_the_chart_does_not_have_fails_the_build(self):
        with self.assertRaises(ValueError) as caught:
            apply_chart_style(waterfall_props(), {'dataLabels': {'measures': {'Margin': {'bold': True}}}})
        self.assertIn('Margin', str(caught.exception))
        self.assertIn('Sales', str(caught.exception))

    def test_show_is_the_only_way_labels_are_switched_on_or_off(self):
        p = apply_chart_style(waterfall_props(), {'dataLabels': {'all': {'bold': True}}})
        self.assertNotIn('enabled', saved_labels(p)['labelStyle'][' Sales'])
        p = apply_chart_style(waterfall_props(), {'dataLabels': {'all': {'show': False}}})
        self.assertFalse(saved_labels(p)['labelStyle'][' Sales']['enabled'])

    def test_bold_and_also_italic_land_in_the_group_series_labels_read(self):
        """For a non-total series the renderer reads commonFontStyle, not fontStyle.

        fontStyle serves only totals, treemap and sunburst; the panel's own bold and italic toggles
        write commonFontStyle. A bold written solely to fontStyle saves cleanly and renders as
        nothing on the bars.
        """
        p = apply_chart_style(waterfall_props(), {'dataLabels': {'all': {
            'bold': True, 'italic': True, 'underline': True}}})
        for key in ('default', ' Sales', 'Gross Sales', 'AC', 'PY'):
            entry = saved_labels(p)['labelStyle'][key]
            self.assertEqual(entry['commonFontStyle'], {'isBold': True, 'isItalic': True})
            self.assertEqual(entry['fontStyle'], {'isBold': True, 'isItalic': True, 'isUnderLine': True})

    def test_a_second_write_keeps_the_labels_it_does_not_name(self):
        p = apply_chart_style(waterfall_props(), {'dataLabels': {'measures': {'Sales': {'bold': True}}}})
        p = apply_chart_style(p, {'dataLabels': {'measures': {'Gross Sales': {'color': 'red'}}}})
        saved = saved_labels(p)['labelStyle']
        sales = {'fontStyle': {'isBold': True}, 'commonFontStyle': {'isBold': True}}
        gross = {'fontColor': 'red', 'contrastColor': False}
        for key in (' Sales', 'AC', ' Sales_TOTAL', 'AC_TOTAL'):
            self.assertEqual(saved[key], sales)
        for key in ('Gross Sales', 'PY', 'Gross Sales_TOTAL', 'PY_TOTAL'):
            self.assertEqual(saved[key], gross)

    def test_a_label_option_the_product_does_not_take_is_refused(self):
        for bad in ({'all': {'colour': 'red'}}, {'all': {'position': 'middle'}}, {'labelStyle': {}},
                    {'all': {'bold': 'yes'}}):
            with self.subTest(labels=bad):
                with self.assertRaises(ValueError):
                    apply_chart_style(waterfall_props(), {'dataLabels': bad})

    def test_only_an_analytics_plus_chart_carries_data_labels(self):
        with self.assertRaises(ValueError):
            apply_chart_style(props(203), {'dataLabels': {'all': {'bold': True}}})

    def test_a_chart_with_no_bound_measures_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            apply_chart_style({'visualType': 50, 'visualState': {}, 'pivotAssignments': []},
                              {'dataLabels': {'all': {'bold': True}}})
        self.assertIn('no bound measures', str(caught.exception))

    def test_data_labels_read_back_from_the_definition(self):
        p = apply_chart_style(waterfall_props(), {'dataLabels': {'all': {'bold': True}}})
        self.assertEqual(data_labels(p)['labelStyle'][' Sales'],
                         {'fontStyle': {'isBold': True}, 'commonFontStyle': {'isBold': True}})
        self.assertIsNone(data_labels(waterfall_props()))

    def test_a_measure_style_overrides_only_the_options_it_names(self):
        p = apply_chart_style(waterfall_props(), {'dataLabels': {'all': {'fontSize': 10, 'bold': False},
                                                                 'measures': {'Sales': {'bold': True}}}})
        saved = saved_labels(p)['labelStyle']
        bold = {'fontStyle': {'isBold': True}, 'commonFontStyle': {'isBold': True}}
        plain = {'fontSize': 10, 'isUserChangedFontSize': True,
                 'fontStyle': {'isBold': False}, 'commonFontStyle': {'isBold': False}}
        self.assertEqual(saved[' Sales'], {**plain, **bold})
        self.assertEqual(saved['Gross Sales'], plain)

    def test_a_font_size_is_marked_as_user_changed(self):
        """Without isUserChangedFontSize a bar-width-based size replaces the authored one at render."""
        p = apply_chart_style(waterfall_props(), {'dataLabels': {'all': {'fontSize': 10}}})
        for entry in saved_labels(p)['labelStyle'].values():
            self.assertEqual(entry['fontSize'], 10)
            self.assertTrue(entry['isUserChangedFontSize'])

class ThemeOwnedFields(unittest.TestCase):
    """The product treats label color, background, size and bold as theme-derived and strips them."""

    def test_describe_names_the_styled_fields_a_theme_change_will_strip(self):
        p = apply_chart_style(waterfall_props(), {'dataLabels': {'all': {
            'bold': True, 'color': 'red', 'background': 'green', 'fontSize': 10, 'position': 'outside'}}})
        self.assertEqual(describe(p)['labelThemeFields'],
                         ['background', 'fontColor', 'fontSize', 'fontStyle.isBold'])

    def test_a_style_of_only_store_safe_fields_reports_nothing_to_strip(self):
        p = apply_chart_style(waterfall_props(), {'dataLabels': {'all': {'show': True, 'position': 'auto'}}})
        self.assertEqual(describe(p)['labelThemeFields'], [])


class Builders(unittest.TestCase):
    def model(self):
        return load(ROOT / 'assets/fixtures/model.json')

    def chart_spec(self, **extra):
        return {'label': 'Sales by Region', 'chartType': 'COLUMN_VERTICAL', 'category': 'Region[Region]',
                'measures': {'AC': {'field': 'Metrics[Units]', 'label': 'Units'},
                             'PY': {'field': 'Metrics[Price]', 'label': 'Price'}}, **extra}

    def test_recipe_chart_keeps_its_theme_and_gains_the_style(self):
        p = recipe_chart(self.model(), self.chart_spec(style=STYLE, theme='ibcs'), Registry())
        self.assertEqual(chart_theme(p), 'ibcs')
        saved = data_labels(p)['labelStyle']
        self.assertEqual(saved['Units']['position'], 'outside')
        self.assertTrue(saved['Units']['fontStyle']['isBold'])
        self.assertEqual(saved['Price']['fontSize'], 10)
        self.assertTrue(saved['Units']['enabled'])
        self.assertNotIn('style', describe(p))

    def test_plain_column_chart_and_card_take_a_style(self):
        model = self.model()
        column = column_chart(model, {'label': 'Sales by Region', 'category': 'Region[Region]',
                                      'field': 'Metrics[Units]', 'style': STYLE}, Registry())
        self.assertTrue(data_labels(column)['labelStyle']['Units']['fontStyle']['isBold'])
        kpi = card(model, {'field': 'Metrics[Units]', 'label': 'Units',
                           'style': {'dataLabels': {'all': {'fontSize': 9}}}}, Registry())
        self.assertEqual(data_labels(kpi)['labelStyle']['default']['fontSize'], 9)
        self.assertEqual(data_labels(chart(model, {'label': 'Sales by Region', 'category': 'Region[Region]',
                                                   'field': 'Metrics[Units]', 'style': STYLE}, Registry())),
                         data_labels(column))

    def test_an_unknown_style_option_is_named(self):
        with self.assertRaises(ValueError) as caught:
            chart(self.model(), {'label': 'Sales by Region', 'category': 'Region[Region]',
                                 'field': 'Metrics[Units]', 'style': {'shadow': True}}, Registry())
        self.assertIn('Unconsumed chart style options: shadow', str(caught.exception))


class PageReach(unittest.TestCase):
    def built(self):
        model, spec = example()
        page = spec['dashboards'][0]
        page['style'] = {'dataLabels': {'all': {'fontSize': 10}}}
        page['charts'] = [{'label': 'Amount by area', 'category': 'Geography[Area]', 'field': 'Facts[Amount]',
                           'aggregation': 'sum', 'style': {'dataLabels': {'all': {'bold': True}}}},
                          {'label': 'Total by area', 'category': 'Geography[Area]', 'field': 'Facts[Total]'}]
        spec['requiredCapabilities'].append('intelligence.charts')
        return build(model, spec)

    def test_a_page_style_reaches_every_card_and_chart(self):
        raw = self.built()['raw']
        named = {}
        for path, entry in raw.items():
            if not path.endswith('properties.json'):
                continue
            p = entry['properties']
            if p.get('visualType') == 50:
                named[p['layerProperties']['layerProperties']['name']] = p
        self.assertEqual(len(named), 5)  # three KPI cards and two charts
        for p in named.values():
            self.assertEqual({e['fontSize'] for e in data_labels(p)['labelStyle'].values()}, {10})
        bold = data_labels(named['Amount by area'])['labelStyle']['default']['fontStyle']
        self.assertEqual(bold, {'isBold': True})
        self.assertNotIn('fontStyle', data_labels(named['Total by area'])['labelStyle']['default'])

    def test_a_page_with_no_style_writes_no_label_slice(self):
        model, spec = example()
        for path, entry in build(model, spec)['raw'].items():
            if path.endswith('properties.json'):
                self.assertNotIn(DATALABELS, entry['properties'].get('visualState', {}))


if __name__ == '__main__':
    unittest.main()
