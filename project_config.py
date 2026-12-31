"""Workspace fields and calculation selection."""
def field(key, label, kind="text", choices=(), default=""):
    return dict(key=key, label=label, kind=kind, choices=choices, default=default)


OWNER = field("owner", "Responsible owner")
NAME = field("name", "Record name")
DATE = field("due", "Next review / due date", "date")
STATUS = field("status", "Status", "select", ("Planned", "In progress", "Complete"))
NOTES = field("notes", "Notes", "long")
LIKELIHOOD = field("likelihood", "Likelihood (1–5)", "scale", default=3)
IMPACT = field("impact", "Impact (1–5)", "scale", default=3)


def project(title, description, fields, metric):
    return dict(title=title, description=description, fields=[NAME, OWNER, *fields, NOTES], metric=metric)


PROJECTS = {
    66: project("Regulatory Compliance Gap Analysis Engine", "Compare current and target maturity for obligations.",
                [field("reference", "Requirement reference"), field("current", "Current maturity (0–5)", "level", default=2),
                 field("target", "Target maturity (0–5)", "level", default=4), DATE, STATUS], "gap"),
}

# Additional workflow fields
PROJECTS[66]["fields"].extend([
    field('remediation', 'Remediation plan', 'long', (), ''),
    field('reviewer', 'Reviewer', 'text', (), ''),
])
