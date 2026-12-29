from django.contrib import admin

from .models import TestType

# Orders are deliberately not editable here: every change must go through the audited workflow.
admin.site.register(TestType)
