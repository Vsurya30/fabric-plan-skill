"""Chart data-label styling, written to the chart store the format panel writes.

The format panel writes `dataLabel.labelStyle`, and that slice persists as the stringified
`hiddenProperties_!!!_dataLabel` member of the chart's `visualState`. On load the host hydrates
known section/property keys and deep-merges the slice over the theme defaults. No feature switch is
on that path, so this is the route that reaches the planner.

Two things it does not survive. A `labelStyle` key the built defaults do not have is dropped
without a word. This build's `savePropertyAgainstRole` default is false, so the keys the renderer
reads are the measure's **field name** plus `default`; entries ride along under the bucket and
`<…>_TOTAL` spellings for builds and rows that look those up, which are inert where they are not.
And applying a Fabric theme strips `fontColor`, `background`, `fontSize` and `fontStyle.isBold`
out of the saved slice and persists the stripped version. Those fields are claimed as saved and
theme-strippable, not as rendered; `theme_owned_fields` lists the ones a chart carries. Series
labels read bold from `commonFontStyle`, which the strip leaves in place, so a `fontStyle`-only
bold renders on totals but not on the bars.

Only data labels are styled here. A chart's IBCS colors come from its spec's `"theme": "ibcs"`
(runtime.ibcs_charts). Chart background, global font and variance labels have no switch-free
saved channel and are not written. Keys the product's validator does not take are refused, so a
wrong style fails the build instead of being dropped in the browser. See references/chart-styling.md.
"""
import copy

from .codec import dumps, loads

# The persisted chart-store slice the Data Label panel writes; a bare `dataLabel` key is dropped,
# as the host only hydrates `<section>_!!!_<property>` keys.
DATALABELS = 'hiddenProperties_!!!_dataLabel'
LABEL_KEYS = ('show', 'display', 'position', 'fontSize', 'color', 'bold', 'italic', 'underline',
              'background', 'showBackground')
LABEL_DISPLAYS = ('auto', 'limited', 'minMax', 'minOnly', 'maxOnly', 'firstLast', 'firstOnly',
                  'lastOnly', 'nthLabel', 'none', 'outlier', 'nthAndLast')
LABEL_POSITIONS = ('auto', 'outside', 'insideTop', 'insideCenter', 'insideBottom', 'center')
STYLE_KEYS = {'dataLabels'}
LABEL_SECTIONS = {'all', 'measures'}
FLAGS = {'show', 'bold', 'italic', 'underline', 'showBackground'}
COLORS = {'color', 'background'}
ENUMS = {'display': LABEL_DISPLAYS, 'position': LABEL_POSITIONS}
# Friendly data-label option -> chart store key.
LABEL_STORE = {'show': 'enabled', 'display': 'display', 'position': 'position',
               'fontSize': 'fontSize', 'color': 'fontColor', 'background': 'background',
               'showBackground': 'showBackgroundColor'}
# Bold, italic and underline live in a nested group, not beside the other fields.
LABEL_FONT_STORE = {'bold': 'isBold', 'italic': 'isItalic', 'underline': 'isUnderLine'}
# The panel's bold and italic also go to commonFontStyle, the group series labels read.
COMMON_FONT_KEYS = ('bold', 'italic')
# The panel's entry for every measure without one of its own.
DEFAULT_LABEL = 'default'
# Fields applying a theme strips from the saved slice. They save; they do not survive a theme
# change, and the strip is re-persisted.
THEME_LABEL_FIELDS = ('background', 'fontColor', 'fontSize', 'fontStyle.isBold')


def _option(value, key, where):
    if key in FLAGS:
        if not isinstance(value, bool):
            raise ValueError(where + ' ' + key + ' is true or false')
    elif key in COLORS:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(where + ' ' + key + ' needs a color string')
        return value.strip()
    elif key == 'fontSize':
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise ValueError(where + ' ' + key + ' needs a positive font size')
    elif key in ENUMS:
        if value not in ENUMS[key]:
            raise ValueError(where + ' ' + key + ' is ' + ' or '.join(ENUMS[key]) + ', not ' + repr(value))
    return value


def _options(value, allowed, where):
    if not isinstance(value, dict):
        raise ValueError(where + ' takes an object of format options')
    unknown = set(value) - set(allowed)
    if unknown:
        raise ValueError(where + ' supports ' + ', '.join(allowed) + ', not ' + ', '.join(sorted(unknown)))
    return {k: _option(v, k, where) for k, v in value.items()}


def _label_entry(options, where):
    """Return one friendly data-label style as the store entry the format panel writes."""
    checked = _options(options, LABEL_KEYS, where)
    entry, font, common = {}, {}, {}
    for key, value in checked.items():
        if key in LABEL_FONT_STORE:
            font[LABEL_FONT_STORE[key]] = value
            if key in COMMON_FONT_KEYS:
                common[LABEL_FONT_STORE[key]] = value
        else:
            entry[LABEL_STORE[key]] = value
    # A theme-driven contrast color wins over fontColor while contrastColor is on.
    if 'fontColor' in entry:
        entry['contrastColor'] = False
    # background is only read when the label's background is switched on.
    if 'background' in entry and 'showBackgroundColor' not in entry:
        entry['showBackgroundColor'] = True
    # A bare fontSize is replaced by the bar-width-based size unless the user changed it.
    if 'fontSize' in entry:
        entry['isUserChangedFontSize'] = True
    if font:
        entry['fontStyle'] = font
    # Series labels read bold/italic from commonFontStyle; fontStyle only serves totals,
    # treemap and sunburst, and the panel writes both groups.
    if common:
        entry['commonFontStyle'] = common
    return entry


def _label_keys(properties):
    """Return the measure keys the data-label panel writes, and every name each answers to.

    With `commonSettings.savePropertyAgainstRole` false, which is the product's default,
    `getDataLabelMeasureList` keys labelStyle by the measure's field name rather than its bucket.
    The name is used verbatim, so a model column that carries a leading space needs it. Authoring
    stays with the label the chart shows, so `customName` resolves onto the same key.

    Each field key also answers to its bucket and `<…>_TOTAL` spellings, which a build with
    savePropertyAgainstRole true (or a total row) looks up; a key the built defaults lack is
    dropped silently on load, so writing them costs nothing where they are inert.
    """
    keys, by_name, aliases = [], {}, {}
    for a in properties.get('pivotAssignments', []):
        if a.get('dataRoleType') != 'Measure':
            continue
        key = a.get('name') or a.get('columnName')
        if not key or key in keys:
            continue
        keys.append(key)
        spellings = [key]
        bucket = a.get('bucketId')
        if bucket:
            spellings += [bucket, bucket + '_TOTAL']
        if key != bucket:
            spellings.append(key + '_TOTAL')
        aliases[key] = spellings
        for alias in (a.get('customName'), a.get('name'), a.get('columnName')):
            if alias and alias not in by_name:
                by_name[alias] = key
    return keys, by_name, aliases


def data_label_entries(labels, properties):
    """Return {store key: entry} for a friendly dataLabels section.

    `all` writes the panel's `default` entry and each bound measure, since `default` is only a
    renderer fallback for measures that carry no entry of their own. Every measure also lands under
    its bucket and total spellings (`_label_keys`), so the entry is found whichever addressing the
    product build renders with.
    """
    if not isinstance(labels, dict):
        raise ValueError('dataLabels takes all and measures')
    unknown = set(labels) - LABEL_SECTIONS
    if unknown:
        raise ValueError('dataLabels has no section ' + ', '.join(sorted(unknown))
                         + '; use all or measures')
    keys, by_name, aliases = _label_keys(properties)
    out = {}
    if 'all' in labels:
        if not keys:
            raise ValueError('The chart has no bound measures, so its data labels cannot be addressed')
        entry = _label_entry(labels['all'], 'data label all')
        out = {DEFAULT_LABEL: copy.deepcopy(entry)}
        for key in keys:
            for spelling in aliases[key]:
                out[spelling] = copy.deepcopy(entry)
    if 'measures' in labels:
        measures = labels['measures']
        if not isinstance(measures, dict) or not measures:
            raise ValueError('data label measures names at least one measure label')
        if not keys:
            raise ValueError('The chart has no bound measures, so its data labels cannot be addressed')
        for name, style in measures.items():
            if not isinstance(name, str) or not name.strip():
                raise ValueError('data label measures are keyed by the measure label the chart shows')
            name = name.strip()
            key = by_name.get(name, name if name in keys else None)
            if key is None:
                raise ValueError('The chart has no measure named ' + repr(name) + '; it binds '
                                 + ', '.join(sorted(by_name)))
            entry = _label_entry(style, 'data label ' + repr(name))
            for spelling in aliases[key]:
                out[spelling] = _deep(out.get(spelling) or {}, copy.deepcopy(entry))
    return out


def data_labels(properties):
    """Return the chart's saved data-label store slice, or None when it carries none."""
    value = properties.get('visualState', {}).get(DATALABELS)
    if value is None:
        return None
    if isinstance(value, str):
        value = loads(value)
    if not isinstance(value, dict):
        raise ValueError('The saved ' + DATALABELS + ' is not an object; inspect it before restyling')
    return copy.deepcopy(value)


def _holds(entry, field):
    if not isinstance(entry, dict):
        return False
    if '.' in field:
        head, tail = field.split('.', 1)
        return isinstance(entry.get(head), dict) and tail in entry[head]
    return field in entry


def theme_owned_fields(properties):
    """Return the sorted label fields this chart's slice carries that a theme change strips away."""
    entries = ((data_labels(properties) or {}).get('labelStyle') or {}).values()
    return sorted(field for field in THEME_LABEL_FIELDS if any(_holds(e, field) for e in entries))


def with_data_labels(properties, entries):
    """Return chart properties whose data-label slice carries these store-keyed entries."""
    if not entries:
        raise ValueError('Data labels set nothing; give all or measures')
    out = copy.deepcopy(properties)
    if out.get('visualType') != 50:
        raise ValueError(DATALABELS + ' applies to an ANALYTICS_PLUS chart (visualType 50), not a '
                         + str(out.get('visualType')))
    visual_state = out.setdefault('visualState', {})
    saved = data_labels(out) or {}
    label_style = saved.setdefault('labelStyle', {})
    for role, entry in entries.items():
        label_style[role] = _deep(label_style.get(role) or {}, entry)
    visual_state[DATALABELS] = dumps(saved).strip()
    return out


def _deep(base, override):
    """Return base with override merged in; a value that is not an object replaces what it meets."""
    out = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    return out


def merge_styles(*styles):
    """Return one chart style where a later style replaces only the options it names."""
    out = {}
    for style in styles:
        if style:
            out = _deep(out, style)
    return out


def apply_chart_style(properties, style):
    """Return ANALYTICS_PLUS properties whose data-label store slice carries style["dataLabels"].

    style: {"dataLabels": {"all": {...}, "measures": {<measure label>: {...}}}} with label options
    show, display, position, fontSize, color, bold, italic, underline, background, showBackground.
    Data labels are addressed by the measure label the chart shows. No feature switch is needed.
    """
    if properties.get('visualType') != 50:
        raise ValueError('Chart styling applies to an ANALYTICS_PLUS chart (visualType 50), not a '
                         + str(properties.get('visualType')))
    if not isinstance(style, dict):
        raise ValueError('Chart style takes dataLabels')
    unknown = set(style) - STYLE_KEYS
    if unknown:
        raise ValueError('Unconsumed chart style options: ' + ', '.join(sorted(unknown))
                         + '; supported: dataLabels. Use the chart spec\'s "theme": "ibcs" for IBCS colors')
    entries = data_label_entries(style['dataLabels'], properties) if style.get('dataLabels') else {}
    if not entries:
        raise ValueError('Chart style sets nothing; give dataLabels.all or dataLabels.measures')
    return with_data_labels(copy.deepcopy(properties), entries)
