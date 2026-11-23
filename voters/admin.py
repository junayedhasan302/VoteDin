from django.contrib import admin
from voters.models import Department, Institution, VoterProfile


@admin.register(Institution)
class InstitutionAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'email_domain', 'is_active')
    search_fields = ('name', 'code')


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'institution', 'is_active')
    list_filter = ('institution', 'is_active')


@admin.register(VoterProfile)
class VoterProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'student_id', 'institution', 'department', 'intake', 'membership_status', 'identity_verification_status')
    list_filter = ('identity_verification_status', 'membership_status', 'institution', 'department')
    search_fields = ('user__username', 'user__full_name', 'student_id', 'intake')
