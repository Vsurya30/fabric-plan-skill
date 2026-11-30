"""Recognize column-relative calculations. Template variables are roles for the author to bind."""
import calendar
from decimal import Decimal
import re

UNITS = {'day': 'D', 'month': 'M', 'quarter': 'Q', 'year': 'Y'}
MONTHS = {name.lower(): i for names in (calendar.month_name, calendar.month_abbr)
          for i, name in enumerate(names) if name}
MONTH_YEAR = re.compile(r'\b(' + '|'.join(MONTHS) + r')\s+((?:20|19)\d{2})\b')
RELATIVE = re.compile(r"\b(last|previous|prior|preceding|next|following)\s+(day|month|quarter|year)\b"
                      r"|\b(day|month|quarter|year)\s+(before|earlier|ago|later)\b|\b(yesterday|tomorrow)\b")
RECURRING = re.compile(r'\b(?:each|every|per)\s+(month|quarter|year)\b'
                       r'|\b(month|quarter|year)[ -](?:over|on|to)[ -]\2\b'
                       r'|\b(month|quarter|year)ly\b|\b(annual)ly\b')
PERCENT = re.compile(r'(?<![\d.-])(\d+(?:\.\d+)?)\s*(?:%|percent\b|per cent\b)')
PERIOD_WINDOW = re.compile(r'\b(?:last|past|previous|next|trailing)\s+(?:\d+|two|three|four|five|six|seven|twelve)'
                           r'\s+(?:(?:completed|closed|full)\s+)?(?:days|months|quarters|years)\b')
AGGREGATES = {
    'MAX': r'\b(?:highest|largest|maximum|greatest|peak|biggest)\b',
    'MIN': r'\b(?:lowest|smallest|minimum|least)\b',
    'AVERAGE': r'\b(?:average|mean)\b',
    'SUM': r'\b(?:total|sum)\b|\badd up\b',
}


def _trend(text, relative, period_match):
    rates = PERCENT.findall(text)
    if len(rates) != 1 or re.search(r'(?:%|percent(?:age)?)\s*(?:points?|of)\b', text):
        return
    up = re.search(r'\b(?:grow|raise|increase|compound|climb|rise|uplift|higher|more|up|boost|escalate)\b', text)
    down = re.search(r'\b(?:reduce|decrease|shrink|cut|trim|drop|fall|decline|lower|less|down|discount)\b', text)
    if bool(up) == bool(down):
        return
    recurring = RECURRING.search(text)
    if relative and relative[0] == -1:
        unit = relative[1]
    elif recurring and not relative:
        unit = next(value for value in recurring.groups() if value)
    else:
        return
    method = {'month': 'ADDMONTH', 'quarter': 'ADDQUARTER', 'year': 'ADDYEAR', 'annual': 'ADDYEAR'}.get(unit)
    if method:
        factor = 1 + (1 if up else -1) * Decimal(rates[0]) / 100
        base = f'COLUMN.{method}(-1)'
        # An explicitly named prior-period driver may belong to a different series.
        if period_match and re.match(r"'s (?!value\b|amount\b|level\b|figure\b)\w", text[period_match.end():]):
            base = f'VALUEAT(${{source}}, "-1{UNITS[unit]}")'
        return f'{base} * {format(factor.normalize(), "f")}'


def _relative_period(match):
    if match:
        direction, unit, suffix_unit, suffix, single_day = match.groups()
        forward = direction in ('next', 'following') or suffix == 'later' or single_day == 'tomorrow'
        return (1 if forward else -1, unit or suffix_unit or 'day')


def _positional(text):
    if re.search(r'\b(?:month|week|day|quarter|year)s?\b|\b(?:second|third|last \d+) (?:stage|step|column)', text):
        return
    axis = re.search(r'\b(?:milestones?|stages?|steps?|checkpoints?|phases?|columns?|positions?|gates?|legs?|stations?)\b'
                     r'|\b(?:in sequence|in process order|left to right|ordered sequence)\b', text)
    span = re.search(r'\b(?:running|cumulative|so far|to date)\b'
                     r'|\b(?:first|start|kickoff|beginning)\b.*\b(?:through|until|up to|to this|to each)\b'
                     r'|\b(?:at each|at every|through each|through the current)\b.*\b(?:since|from) the (?:first|start|beginning)\b', text)
    if axis and span:
        aggregates = [name for name, pattern in AGGREGATES.items() if re.search(pattern, text)]
        if not aggregates and re.search(r'\b(?:cumulative|accumulated)\b', text):
            aggregates.append('SUM')
        if len(aggregates) == 1:
            return aggregates[0] + '(SELECT(${measure}, 1, COLUMN.LEAFINDEX))'


def match_formula(query):
    """Return a formula pattern for a supported relationship, otherwise defer to normal discovery."""
    text = ' '.join(query.lower().replace('’', "'").split())
    if re.search(r'\b(?:format|color|colour|hide|reorder|resize|sort|chart|dashboard|slicer|'
                 r'rolling forecast|open periods?|closed actuals|editable|do not|never|unless|only if)\b', text):
        return
    # Time windows and comparisons with multiple baselines need their own authoring decisions.
    if PERIOD_WINDOW.search(text) or re.search(r'\b(?:rolling|trailing|ytd|qtd|year to date|between)\b', text):
        return
    positional = _positional(text)
    if positional:
        return positional
    if re.search(r'\b(?:since|through|until|from .+ to)\b', text):
        return
    dates = MONTH_YEAR.findall(text)
    periods = list(RELATIVE.finditer(text))
    if len(dates) + len(periods) > 1:
        return
    period_match = periods[0] if periods else None
    relative = _relative_period(period_match)
    if not dates and not re.search(r'\b(?:difference|compare|variance|percentage change|what was|how much did|did .+ (?:grow|rise|fall))\b', text):
        trend = _trend(text, relative, period_match)
        if trend:
            return trend
    if not (dates or relative):
        return
    if PERCENT.search(text) or re.search(r'\b(?:percentage points?|percent change|growth rate|percentage change)\b', text):
        return
    if re.search(r'\b(?:what date|which date|what month|schedule|reschedule|due date)\b', text):
        return
    # Accept an unfamiliar measure name when the request expressly asks for a value.
    source = re.search(r'\b(?:rate|price|fee|index|balance|cost|sales|units|volume|demand|'
                       r'quantity|actuals?|premium|tariff|budget|plan|yield|margin|revenue)\b', text)
    retrieval = re.search(r'\b(?:show|retrieve|look up|use|take|bring forward|carry forward|what was)\b', text)
    if not (source or retrieval):
        return
    if dates:
        month, year = dates[0]
        at = f'DATE({year}, {MONTHS[month]}, 1)'
    else:
        offset, unit = relative
        at = f'"{offset}{UNITS[unit]}"'
    lookup = 'VALUEAT(${source}, ' + at + ')'
    pricing = re.search(r'(?:^|[.!?]\s+|\bto\s+)(?:please )?(?:cost|price|value)\b.+\b(?:using|at|with)\b'
                        r'|\b(?:multiply|times|multiplied by)\b', text)
    if pricing and re.search(r'\b(?:rate|price|fee|tariff|premium|unit cost)\b', text) and not re.search(r'\b(?:compare|difference|above|below)\b', text):
        return '${quantity} * ' + lookup
    if re.search(r'\b(?:how far|difference|above or below|minus|gap)\b', text):
        return '${current} - ' + lookup
    return lookup
