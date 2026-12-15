from django import forms
from django.template.loader import render_to_string
from dcim.models import Site, Location
from extras.dashboard.forms import DashboardWidgetForm
from extras.dashboard.widgets import DashboardWidget, register_widget

from .views import collect_matrix_context


class CompactRackSpaceWidgetForm(DashboardWidgetForm):
    site = forms.ModelChoiceField(
        queryset=Site.objects.filter(racks__isnull=False).distinct().order_by('name'),
        required=False,
        label='Площадка',
        help_text='Оставьте пустым для отображения всех площадок'
    )
    location = forms.ModelChoiceField(
        queryset=Location.objects.filter(racks__isnull=False).distinct().order_by('name'),
        required=False,
        label='Локация',
        help_text='Оставьте пустым для отображения всех локаций'
    )


@register_widget
class CompactRackSpaceWidget(DashboardWidget):
    default_title = 'Компактный RackSpace'
    description = 'Матрица заполненности стоек (тепловая карта)'
    template_name = 'netbox_compact_rackspace/widget.html'
    form = CompactRackSpaceWidgetForm
    width = 12
    height = 5

    def render(self, request):
        if not request.user.has_perm('dcim.view_rack'):
            return ''

        site_id = self.config.get('site')
        location_id = self.config.get('location')

        site_slug = None
        if site_id:
            site = Site.objects.filter(pk=site_id).first()
            if site:
                site_slug = site.slug

        context = collect_matrix_context(
            selected_site_slug=site_slug,
            selected_location_id=str(location_id) if location_id else None,
        )
        context['widget'] = self
        context['site_slug'] = site_slug or ''
        context['location_id'] = str(location_id) if location_id else ''

        return render_to_string(self.template_name, context, request=request)
