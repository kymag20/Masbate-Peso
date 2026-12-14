from django.core.cache import cache
from peso.models import PESOOffice, Employer, Jobseeker, Vacancy, UserProfile


def peso_global_context(request):
    """
    Supplies global context for the modern sidebar, user profile card,
    notification bell dropdown, and top bar filter dropdowns.
    Skips all DB queries for unauthenticated requests (/login/, /register/).
    """
    empty_ctx = {
        'peso_offices_list': [],
        'total_employers_badge': 0,
        'total_offices_badge': 0,
        'total_jobseekers_badge': 0,
        'total_vacancies_badge': 0,
        'user_profile': None,
        'pending_approvals_count': 0,
        'pending_approvals_preview': [],
    }

    user = getattr(request, 'user', None)
    if not user or not user.is_authenticated:
        return empty_ctx

    try:
        try:
            profile = user.peso_profile
        except Exception:
            profile = None

        cached_badges = cache.get('peso_global_badges_v1')
        if cached_badges is None:
            offices = list(PESOOffice.objects.filter(status='Active').order_by('name'))
            cached_badges = {
                'peso_offices_list': offices,
                'total_employers_badge': Employer.objects.count(),
                'total_offices_badge': PESOOffice.objects.count(),
                'total_jobseekers_badge': Jobseeker.objects.count(),
                'total_vacancies_badge': Vacancy.objects.count(),
            }
            cache.set('peso_global_badges_v1', cached_badges, 30)

        pending_count = 0
        pending_preview = []
        if user.is_superuser or (profile and profile.is_provincial_admin):
            pending_data = cache.get('peso_pending_approvals_data_v1')
            if pending_data is None:
                pending_qs = UserProfile.objects.filter(
                    approval_status=UserProfile.STATUS_PENDING
                ).select_related('user', 'peso_office').order_by('-created_at')
                pending_count = pending_qs.count()
                pending_preview = list(pending_qs[:5])
                cache.set('peso_pending_approvals_data_v1', (pending_count, pending_preview), 15)
            else:
                pending_count, pending_preview = pending_data

        return {
            **cached_badges,
            'user_profile': profile,
            'pending_approvals_count': pending_count,
            'pending_approvals_preview': pending_preview,
        }
    except Exception:
        return empty_ctx
