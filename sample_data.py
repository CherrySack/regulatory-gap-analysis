"""Illustrative business examples for the optional demo workspace."""
from datetime import date, timedelta

PID = 66
NAMES = ['Supplier review requirement', 'Policy review cadence', 'Retention review process', 'Reporting obligation', 'Approval documentation']
OWNERS = ['Operations', 'Finance', 'Procurement', 'People Operations', 'Business Planning']
NOTES = ['Review assumptions with the accountable business owner before the next cycle.', 'Collect the supporting figures and confirm the proposed approach.', 'Review completed and recorded for the current reporting period.', 'Follow-up actions are being tracked for the next review.', 'Initial assessment scheduled for the next planning cycle.']

def examples(fields):
    for i, name in enumerate(NAMES):
        row = {f['key']: f['default'] for f in fields}
        for f in fields:
            if f['kind'] == 'select':
                row[f['key']] = f['choices'][0]
        row.update(name=name, owner=OWNERS[i], notes='Illustrative example. ' + NOTES[i],
                   due=(date.today() + timedelta(days=[7,-3,18,34,60][i])).isoformat())
        if 'status' in row:
            row['status'] = ['Planned','In progress','Complete','In progress','Planned'][i]
        if 'stage' in row:
            row['stage'] = ['Draft','Review','Approved','Review','Draft'][i]
            if row['stage'] == 'Approved':
                row['approver'] = 'Policy review panel'
                row['approved_on'] = date.today().isoformat()
        if i and 'likelihood' in row:
            row['likelihood'] = [3,4,2,5,2][i]
            row['impact'] = [3,4,3,4,2][i]
        if i and 'frequency' in row:
            row['frequency'] = [1,2,0.5,3,1][i]
        if i and 'current' in row:
            row['current'] = [2,1,3,2,4][i]
        if i and 'actual' in row:
            row['actual'] = [6,10,7,9,5][i]
        yield row
