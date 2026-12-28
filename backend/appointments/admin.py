from django.contrib import admin

from .models import Doctor, Session

admin.site.register([Doctor, Session])
