import math
from django.shortcuts import render
from django.views.generic import View
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.db.models import Prefetch
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from dcim.models import Site, Location, Rack, Device


def build_rack_cards(racks):
    cards = []
    for rack in racks:
        total_u = rack.u_height
        slot_map = {}

        for dev in rack.prefetched_devices:
            u_span = math.ceil(dev.device_type.u_height) if dev.device_type else 1
            for offset in range(max(1, u_span)):
                slot_map[dev.position + offset] = dev

        slots = []
        for u in range(total_u, 0, -1):
            dev = slot_map.get(u)
            above_dev = slot_map.get(u + 1)
            is_same_above = bool(dev and above_dev and dev.pk == above_dev.pk)
            slots.append({
                'u_num': u,
                'is_occupied': bool(dev),
                'is_same_above': is_same_above,
                'device_name': dev.name if dev else '',
                'device_url': f'/dcim/devices/{dev.pk}/' if dev else '',
            })


        used_u = sum(1 for s in slots if s['is_occupied'])
        pct = int((used_u / total_u) * 100) if total_u > 0 else 0
        color = '#28a745' if pct < 40 else ('#ffc107' if pct < 80 else '#dc3545')

        cards.append({
            'id': rack.pk,
            'name': rack.name,
            'total_u': total_u,
            'utilization': pct,
            'header_color': color,
            'units': slots,
        })
    return cards


def collect_matrix_context(selected_site_slug=None, selected_location_id=None):
    all_sites = Site.objects.filter(racks__isnull=False).distinct().order_by('name')

    all_locations = Location.objects.filter(racks__isnull=False).distinct().order_by('name')
    if selected_site_slug:
        all_locations = all_locations.filter(site__slug=selected_site_slug)
        if selected_location_id and not all_locations.filter(id=selected_location_id).exists():
            selected_location_id = None

    sites_query = Site.objects.filter(racks__isnull=False).distinct().order_by('name')
    if selected_site_slug:
        sites_query = sites_query.filter(slug=selected_site_slug)

    devices_prefetch = Prefetch(
        'devices',
        queryset=Device.objects.exclude(position__isnull=True)
        .select_related('device_type')
        .only('id', 'name', 'rack_id', 'position', 'device_type__u_height'),
        to_attr='prefetched_devices',
    )

    grouped_data = []

    for site in sites_query:
        site_info = {
            'name': site.name,
            'locations': [],
        }

        locations_query = Location.objects.filter(site=site, racks__isnull=False).distinct().order_by('name')
        if selected_location_id:
            locations_query = locations_query.filter(id=selected_location_id)

        if not selected_location_id:
            root_racks = (
                Rack.objects.filter(site=site, location__isnull=True)
                .order_by('name')
                .prefetch_related(devices_prefetch)
            )
            if root_racks.exists():
                site_info['locations'].append({
                    'name': 'Без локации',
                    'racks': build_rack_cards(root_racks),
                })

        for loc in locations_query:
            loc_racks = (
                Rack.objects.filter(location=loc)
                .order_by('name')
                .prefetch_related(devices_prefetch)
            )
            site_info['locations'].append({
                'name': loc.name,
                'racks': build_rack_cards(loc_racks),
            })

        if site_info['locations']:
            grouped_data.append(site_info)

    return {
        'grouped_data': grouped_data,
        'all_sites': all_sites,
        'all_locations': all_locations,
        'selected_site': selected_site_slug,
        'selected_location': selected_location_id,
    }


@method_decorator(never_cache, name='dispatch')
class CompactRackSpaceView(PermissionRequiredMixin, View):
    permission_required = 'dcim.view_rack'

    def get(self, request):
        context = collect_matrix_context(
            selected_site_slug=request.GET.get('site'),
            selected_location_id=request.GET.get('location'),
        )
        widget_id = request.GET.get('widget_id')
        if widget_id:
            context['widget_id'] = widget_id
            template_name = 'netbox_compact_rackspace/partials/widget_body.html'
        elif request.headers.get('HX-Request'):
            template_name = 'netbox_compact_rackspace/partials/matrix.html'
        else:
            template_name = 'netbox_compact_rackspace/dashboard.html' 
        return render(request, template_name, context)
