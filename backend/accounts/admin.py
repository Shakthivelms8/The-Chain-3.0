from django.contrib import admin
from .models import *

admin.site.register(CustomUser)
admin.site.register(UserProfile)
admin.site.register(Blog)
admin.site.register(JournalImage)
admin.site.register(Report)
admin.site.register(Library)
admin.site.register(DailyAIUsage)