"""
Search and filters (US-08, FR-6.2, FR-6.3), used by the search page and by
the REST API, so both answer the same question in the same way.
"""

from django.db.models import Q

from .models import AttributeDefinition
from .units import to_base


def filter_entries(entries, form):
    """
    Applies a FilterForm to a queryset of entries. If the form is not valid
    (for example a wrong map area), no filter is used and the page shows the
    error next to the field.
    """
    if not form.is_valid():
        return entries.distinct()
    data = form.cleaned_data
    if data["q"]:
        q = data["q"]
        entries = entries.filter(
            Q(title__icontains=q)
            | Q(craft_type__name__icontains=q)
            | Q(tags__name__icontains=q)
            | Q(place_name__icontains=q)
            | Q(personal_story__icontains=q)
        )
    if data["craft_type"]:
        entries = entries.filter(craft_type=data["craft_type"])
    if data["color"]:
        entries = entries.filter(colors=data["color"])
    if data["tag"]:
        entries = entries.filter(tags__name=data["tag"].strip().lower())
    if data["place"]:
        entries = entries.filter(place_name__icontains=data["place"].strip())
    if data["area"]:
        # The visible part of the map: only the pins inside the box.
        south, west, north, east = data["area"]
        entries = entries.filter(latitude__gte=south, latitude__lte=north)
        if west <= east:
            entries = entries.filter(longitude__gte=west, longitude__lte=east)
        else:
            # The box crosses the 180th meridian (not in Turkey, but correct).
            entries = entries.filter(Q(longitude__gte=west) | Q(longitude__lte=east))

    # One filter call per field. Each filter() looks at its own value row.
    for definition, kind in form.attribute_filters:
        if kind == "measurement":
            unit = data.get(f"unit_{definition.id}") or definition.unit
            low = data.get(f"min_{definition.id}")
            high = data.get(f"max_{definition.id}")
            # 1 m and 100 cm are the same, because I compare base units.
            if low is not None:
                entries = entries.filter(
                    values__definition=definition, values__number__gte=to_base(low, unit)
                )
            if high is not None:
                entries = entries.filter(
                    values__definition=definition, values__number__lte=to_base(high, unit)
                )
        else:
            chosen = data.get(f"val_{definition.id}")
            if chosen:
                if definition.data_type == AttributeDefinition.MULTIPLE:
                    # Multiple choice values are saved like "|red|indigo|".
                    entries = entries.filter(
                        values__definition=definition, values__text__contains=f"|{chosen}|"
                    )
                else:
                    entries = entries.filter(values__definition=definition, values__text=chosen)

    # distinct(): the joins above can return the same entry twice.
    return entries.distinct()
