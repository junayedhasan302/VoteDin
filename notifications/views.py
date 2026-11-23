from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from notifications.models import Notification


@login_required
def notification_list_view(request):
    qs = Notification.objects.filter(recipient=request.user).order_by('-created_at')
    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    base_tpl = 'layouts/admin_base.html' if request.user.is_staff_portal else 'layouts/voter_base.html'
    return render(request, 'notifications/list.html', {
        'active_nav': 'notifications',
        'base_template': base_tpl,
        'page_obj': page_obj,
    })


@login_required
def notification_mark_read_view(request, pk):
    notif = get_object_or_404(Notification, pk=pk, recipient=request.user)
    notif.is_read = True
    notif.save(update_fields=['is_read'])
    if notif.link and notif.link.startswith('/'):
        return redirect(notif.link)
    return redirect('notifications:list')


@login_required
def notification_mark_all_read_view(request):
    if request.method == 'POST':
        Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
        messages.success(request, 'All notifications marked as read.')
    return redirect('notifications:list')
