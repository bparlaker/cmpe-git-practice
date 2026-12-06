from django import forms
from django.conf import settings
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import (
    AttributeDefinition,
    Category,
    Color,
    Comment,
    CraftEntry,
    CraftType,
    EntryImage,
    EntryPart,
    Material,
    Report,
    Story,
    Tag,
    Technique,
    Tool,
)
from .similar import same_name_exists, similar_names
from .periods import KINDS, parse_period, period_kind, period_year
from .units import to_base, from_base, units_like


def add_bootstrap_classes(form):
    """
    Bootstrap needs a CSS class on every input to look nice. Instead of
    writing the class in every template, I add it here once.
    """
    for field in form.fields.values():
        widget = field.widget
        if isinstance(widget, (forms.CheckboxSelectMultiple, forms.HiddenInput, forms.RadioSelect)):
            continue
        if isinstance(widget, forms.CheckboxInput):
            widget.attrs["class"] = "form-check-input"
            continue
        if isinstance(widget, forms.Select):
            widget.attrs["class"] = "form-select"
        else:
            widget.attrs["class"] = "form-control"


class ColorCheckboxes(forms.CheckboxSelectMultiple):
    """
    The color boxes are round swatches in their own color (idea from the other
    demos: show the color, not only its name). The color goes into a CSS
    variable on each box, style.css paints the box with it.
    """

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex, attrs)
        color = getattr(value, "instance", None)
        if color is not None:
            option["attrs"]["style"] = f"--swatch: {color.hex_code}"
            option["attrs"]["class"] = "swatch"
            option["attrs"]["title"] = f"{color.name} {color.hex_code}"
        return option


class DecimalCommaField(forms.FloatField):
    """
    A number field that also accepts a comma: "1,5" is the same as "1.5".
    In Turkey people write decimals with a comma, and in the user test a
    comma made the whole search form invalid, so no filter was used at all.
    """

    # A text box and not <input type="number">: a number box in the browser
    # does not let you type "1,5" in many browsers, so the comma never reached
    # the server. inputmode="decimal" still opens the number keyboard on a phone.
    widget = forms.TextInput(attrs={"inputmode": "decimal"})

    def to_python(self, value):
        if isinstance(value, str):
            value = value.strip().replace(",", ".")
        return super().to_python(value)


class SignUpForm(UserCreationForm):
    """Django's own sign up form plus an e-mail field (FR-1.1)."""

    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ["username", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        add_bootstrap_classes(self)

    def clean_email(self):
        # Two accounts with the same e-mail would be confusing, so I block it.
        email = self.cleaned_data["email"]
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("This e-mail is already used.")
        return email


class MultipleImageInput(forms.ClearableFileInput):
    # Django needs this flag to let me pick more than one file at once.
    allow_multiple_selected = True


class MultipleImageField(forms.ImageField):
    """An image field that accepts a list of files (FR-3.7: one or more images)."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleImageInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_clean = super().clean
        if isinstance(data, (list, tuple)):
            return [single_clean(d, initial) for d in data]
        if data:
            return [single_clean(data, initial)]
        return []


class EntryForm(forms.Form):
    """
    The form for adding a craft entry.

    The fixed part (title, place, colors, tags, story) is the same for every
    craft type. The rest of the fields are built from the attribute
    definitions of the chosen craft type, so a kilim form and an ebru form
    look different. There is no way to add your own field here (FR-3.2).
    """

    title = forms.CharField(max_length=150)
    latitude = forms.FloatField(widget=forms.HiddenInput)
    longitude = forms.FloatField(widget=forms.HiddenInput)
    place_name = forms.CharField(max_length=150, required=False)
    colors = forms.ModelMultipleChoiceField(
        queryset=Color.objects.all(),
        widget=ColorCheckboxes,
        required=False,
    )
    tags = forms.CharField(
        required=False,
        help_text="Separate tags with commas, for example: kayseri, dowry",
    )
    # Only needed when a new tag looks like a typo of an existing tag.
    confirm_new_tags = forms.BooleanField(
        required=False,
        label="Yes, I really want to create these new tags",
    )
    images = MultipleImageField(required=False)
    # Demo feedback: a photo needs a text that says what it shows (for screen
    # readers and when the photo does not load), and the date it was taken.
    # One text and one date for the photos uploaded together, the owner can
    # change them one by one later on the edit page.
    image_alt_text = forms.CharField(
        max_length=200,
        required=False,
        label="What do the new photos show?",
        widget=forms.TextInput(attrs={"placeholder": "For example: the kilim on the floor of the guest room"}),
    )
    image_taken_on = forms.DateField(
        required=False,
        label="When were they taken?",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    video_url = forms.URLField(
        required=False,
        label="Video link (optional)",
        assume_scheme="https",
        widget=forms.URLInput(attrs={"placeholder": "https://www.youtube.com/watch?v=..."}),
        help_text="A video of the object or of how it is made, for example on YouTube.",
    )
    # "As a whole or by parts" (demo feedback). With parts, every part gets its
    # own dimensions and materials below the form.
    has_parts = forms.TypedChoiceField(
        label="How do you want to describe it?",
        choices=[(False, "As one object"), (True, "By its parts (a set, a costume, a tent...)")],
        coerce=lambda v: v in (True, "True", "true", "1"),
        widget=forms.RadioSelect,
        initial=False,
        required=False,
    )
    personal_story = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 4}),
        required=False,
        help_text="The only free text field. Tell the story of this object.",
    )

    def __init__(self, *args, craft_type, entry=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.craft_type = craft_type
        self.definitions = list(craft_type.attributes.all())

        # The latitude and longitude are hidden, the map fills them in.
        # I give a clear error if the user forgot to drop a pin.
        self.fields["latitude"].error_messages["required"] = "Please drop a pin on the map."
        self.fields["longitude"].error_messages["required"] = "Please drop a pin on the map."

        # I build one form field (or two for measurements) per attribute.
        for d in self.definitions:
            self.fields.update(self.make_fields(d))

        # When editing, I fill in the values the entry already has.
        if entry is not None:
            self.fill_initial(entry)

        add_bootstrap_classes(self)

    def make_fields(self, d):
        name = f"attr_{d.id}"
        label = d.name
        if d.data_type == AttributeDefinition.MEASUREMENT:
            return {
                name: DecimalCommaField(label=label, required=d.required, min_value=0),
                name + "_unit": forms.ChoiceField(
                    label=label + " unit",
                    choices=[(u, u) for u in units_like(d.unit)],
                    initial=d.unit,
                    # The unit is not required alone: if the number is empty,
                    # the unit does not matter. If it is missing I use the default.
                    required=False,
                ),
            }
        if d.data_type == AttributeDefinition.SINGLE:
            choices = [("", "---")] + [(c, c) for c in d.choices_list()]
            return {name: forms.ChoiceField(label=label, choices=choices, required=d.required)}
        if d.data_type == AttributeDefinition.MULTIPLE:
            return {
                name: forms.MultipleChoiceField(
                    label=label,
                    choices=[(c, c) for c in d.choices_list()],
                    widget=forms.CheckboxSelectMultiple,
                    required=d.required,
                )
            }
        if d.data_type == AttributeDefinition.YES_NO:
            choices = [("", "---"), ("Yes", "Yes"), ("No", "No")]
            return {name: forms.ChoiceField(label=label, choices=choices, required=d.required)}
        if d.data_type == AttributeDefinition.PERIOD:
            # Demo feedback: not any text, but a year, a range, an exact date,
            # a century or "unknown". The second box chooses the kind, the
            # text is checked in clean() (see periods.py).
            return {
                name: forms.CharField(
                    label=label,
                    max_length=50,
                    required=False,
                    widget=forms.TextInput(attrs={"placeholder": "1965, 1950-1970, 1965-04-23 or 19th century"}),
                ),
                name + "_unit": forms.ChoiceField(label=label + " kind", choices=KINDS, required=False),
            }
        # Short text, for example the maker's name.
        return {name: forms.CharField(label=label, max_length=100, required=d.required)}

    def fill_initial(self, entry):
        self.initial.update(
            {
                "title": entry.title,
                "latitude": entry.latitude,
                "longitude": entry.longitude,
                "place_name": entry.place_name,
                "colors": list(entry.colors.all()),
                "tags": ", ".join(t.name for t in entry.tags.all()),
                "personal_story": entry.personal_story,
                "video_url": entry.video_url,
                "has_parts": entry.has_parts,
            }
        )
        for v in entry.values.all():
            name = f"attr_{v.definition_id}"
            if v.definition.data_type == AttributeDefinition.MEASUREMENT:
                # "105" instead of "105.0" in the box.
                self.initial[name] = f"{from_base(v.number, v.definition.unit):g}"
                self.initial[name + "_unit"] = v.definition.unit
            elif v.definition.data_type == AttributeDefinition.MULTIPLE:
                self.initial[name] = v.multiple_values()
            else:
                self.initial[name] = v.text
                if v.definition.data_type == AttributeDefinition.PERIOD:
                    self.initial[name + "_unit"] = period_kind(v.text)

    def clean_images(self):
        images = self.cleaned_data.get("images") or []
        for img in images:
            # NFR-4: only JPG or PNG, at most 5 MB.
            if img.size > settings.MAX_IMAGE_SIZE:
                raise forms.ValidationError(f"{img.name} is bigger than 5 MB.")
            if not img.name.lower().endswith((".jpg", ".jpeg", ".png")):
                raise forms.ValidationError(f"{img.name} is not a JPG or PNG file.")
        return images

    def clean(self):
        cleaned = super().clean()
        # "Kayseri, dowry ,," -> ["kayseri", "dowry"]
        names = []
        for part in cleaned.get("tags", "").split(","):
            name = part.strip().lower()
            if name and name not in names:
                names.append(name)

        # FR-4.3: if a new tag is almost the same as an existing one, it is
        # probably a typo, so I ask "Did you mean ...?" before creating it.
        existing = list(Tag.objects.values_list("name", flat=True))
        hints = []
        for name in names:
            if name in existing:
                continue
            close = similar_names(name, existing, max_distance=2)
            if close:
                hints.append(f'"{name}": did you mean "{close[0]}"?')
        if hints and not cleaned.get("confirm_new_tags"):
            self.add_error(
                "tags",
                "Some tags look like existing ones. "
                + " ".join(hints)
                + " Fix the tag, or tick the box below to create it anyway.",
            )
        cleaned["tags"] = names

        # Periods: check the text and bring it to one clean form.
        for d in self.definitions:
            if d.data_type != AttributeDefinition.PERIOD:
                continue
            name = f"attr_{d.id}"
            text, error = parse_period(cleaned.get(name, ""), cleaned.get(name + "_unit", ""))
            if error:
                self.add_error(name, error)
            elif d.required and not text:
                self.add_error(name, "This field is required. Choose Unknown if nobody knows.")
            else:
                cleaned[name] = text
        return cleaned

    def attribute_fields(self):
        """
        Pairs of (definition, field, unit field) so the template can show
        each measurement and its unit next to each other.
        """
        rows = []
        for d in self.definitions:
            name = f"attr_{d.id}"
            unit_field = self[name + "_unit"] if name + "_unit" in self.fields else None
            rows.append((d, self[name], unit_field))
        return rows

    def attribute_values(self):
        """
        Turns the cleaned form data into (definition, number, text) so the
        view can save AttributeValue rows. Empty optional fields are skipped.
        """
        result = []
        for d in self.definitions:
            name = f"attr_{d.id}"
            value = self.cleaned_data.get(name)
            if value in (None, "", []):
                continue
            if d.data_type == AttributeDefinition.MEASUREMENT:
                unit = self.cleaned_data.get(name + "_unit") or d.unit
                result.append((d, to_base(value, unit), ""))
            elif d.data_type == AttributeDefinition.MULTIPLE:
                result.append((d, None, "|" + "|".join(value) + "|"))
            elif d.data_type == AttributeDefinition.PERIOD:
                # The first year is saved as a number too, for the year filter.
                result.append((d, period_year(value), value))
            else:
                result.append((d, None, value))
        return result


def names_from_text(text):
    """ "wool, Goat hair,, wool" -> ["wool", "goat hair"] """
    names = []
    for part in (text or "").split(","):
        name = " ".join(part.split()).lower()
        if name and name not in names:
            names.append(name)
    return names


class PartForm(forms.ModelForm):
    """
    One part of a multipart craft (demo feedback). The dimensions are typed in
    one unit for the whole part and saved in cm, like the other measurements.
    Materials and techniques are typed as names with commas, the browser
    suggests the names that are already in the archive.
    """

    UNITS = ["cm", "m", "mm", "in"]

    width = DecimalCommaField(required=False, min_value=0)
    length = DecimalCommaField(required=False, min_value=0)
    depth = DecimalCommaField(required=False, min_value=0)
    diameter = DecimalCommaField(required=False, min_value=0)
    unit = forms.ChoiceField(choices=[(u, u) for u in UNITS], initial="cm", required=False)
    materials_text = forms.CharField(
        required=False,
        label="Materials",
        widget=forms.TextInput(attrs={"placeholder": "for example: wool, cotton", "list": "material-names"}),
    )
    techniques_text = forms.CharField(
        required=False,
        label="Techniques",
        widget=forms.TextInput(attrs={"placeholder": "for example: slit tapestry", "list": "technique-names"}),
    )
    tools_text = forms.CharField(
        required=False,
        label="Tools",
        widget=forms.TextInput(attrs={"placeholder": "for example: loom, shuttle", "list": "tool-names"}),
    )
    colors = forms.ModelMultipleChoiceField(
        queryset=Color.objects.all(), widget=ColorCheckboxes, required=False
    )

    class Meta:
        model = EntryPart
        fields = ["name", "piece_count", "patterns"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "For example: cushion cover"}),
            "patterns": forms.TextInput(attrs={"placeholder": "for example: elibelinde, kurt ağzı"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["piece_count"].label = "How many pieces"
        self.fields["piece_count"].widget.attrs["min"] = 1
        if self.instance.pk:
            # The saved numbers are in cm, so the form shows them in cm.
            for name in ["width", "length", "depth", "diameter"]:
                value = getattr(self.instance, name)
                self.initial[name] = f"{value:g}" if value is not None else None
            self.initial["materials_text"] = ", ".join(m.name for m in self.instance.materials.all())
            self.initial["techniques_text"] = ", ".join(t.name for t in self.instance.techniques.all())
            self.initial["tools_text"] = ", ".join(t.name for t in self.instance.tools.all())
            self.initial["colors"] = list(self.instance.colors.all())
        add_bootstrap_classes(self)

    def clean(self):
        cleaned = super().clean()
        unit = cleaned.get("unit") or "cm"
        for name in ["width", "length", "depth", "diameter"]:
            if cleaned.get(name) is not None:
                cleaned[name] = to_base(cleaned[name], unit)
        return cleaned

    def save(self, commit=True):
        part = super().save(commit=False)
        for name in ["width", "length", "depth", "diameter"]:
            setattr(part, name, self.cleaned_data.get(name))
        if commit:
            part.save()
            part.materials.set(
                [Material.objects.get_or_create(name=n)[0] for n in names_from_text(self.cleaned_data["materials_text"])]
            )
            part.techniques.set(
                [Technique.objects.get_or_create(name=n)[0] for n in names_from_text(self.cleaned_data["techniques_text"])]
            )
            part.tools.set([Tool.objects.get_or_create(name=n)[0] for n in names_from_text(self.cleaned_data["tools_text"])])
            part.colors.set(self.cleaned_data["colors"])
        return part


# extra=0: the "Add a part" button adds empty forms in the browser, so a
# user who describes the object as a whole never sees an empty part form.
PartFormSet = forms.inlineformset_factory(
    CraftEntry, EntryPart, form=PartForm, extra=0, can_delete=True, max_num=30, validate_max=True
)


class ImageInfoForm(forms.ModelForm):
    """On the edit page: the text and date of each photo, and a box to delete it."""

    class Meta:
        model = EntryImage
        fields = ["alt_text", "taken_on"]
        labels = {"alt_text": "What does this photo show?", "taken_on": "Taken on"}
        widgets = {"taken_on": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        add_bootstrap_classes(self)


ImageInfoFormSet = forms.inlineformset_factory(
    CraftEntry, EntryImage, form=ImageInfoForm, extra=0, can_delete=True
)


class StoryForm(forms.ModelForm):
    """A story about someone else's entry (demo feedback: others have stories too)."""

    class Meta:
        model = Story
        fields = ["text"]
        labels = {"text": "Your story about this object"}
        widgets = {
            "text": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Do you know this object or one like it? Who made it, where was it used, what do you remember?",
                }
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        add_bootstrap_classes(self)

    def clean_text(self):
        text = self.cleaned_data["text"].strip()
        if len(text) < 20:
            raise forms.ValidationError("A story needs at least 20 characters.")
        return text


class CraftTypeForm(forms.ModelForm):
    """
    A user defines a new craft type (FR-2.3). The fields of the type are
    added below it with AttributeFormSet.
    """

    confirm_new_name = forms.BooleanField(
        required=False,
        label="This is really a new name, not one of the suggested ones",
    )
    # Demo feedback: the fixed families were too limiting. A user can make a
    # new family, and also a new domain for it, when nothing in the list fits.
    new_family = forms.CharField(
        required=False,
        max_length=100,
        label="Or a new family",
        widget=forms.TextInput(attrs={"placeholder": "for example: Basketry"}),
    )
    new_domain = forms.CharField(
        required=False,
        max_length=100,
        label="Domain of the new family",
        widget=forms.TextInput(attrs={"placeholder": "an existing domain or a new one", "list": "domain-names"}),
    )

    class Meta:
        model = CraftType
        fields = ["name", "category", "description", "still_practiced"]
        labels = {"category": "Family (optional)", "still_practiced": "Is this craft still made today?"}
        help_texts = {
            "category": "Choose a family if one fits. A craft that fits no family is listed under \"Other crafts\"."
        }
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # A craft type can only hang under a family (level 2), not a domain.
        self.fields["category"].queryset = Category.objects.exclude(parent=None)
        self.fields["category"].required = False
        self.fields["category"].empty_label = "No family (Other crafts)"
        self.fields["still_practiced"].required = False
        add_bootstrap_classes(self)

    def clean_still_practiced(self):
        return self.cleaned_data.get("still_practiced") or "unknown"

    def check_new_family(self, cleaned):
        family = " ".join(cleaned.get("new_family", "").split())
        domain = " ".join(cleaned.get("new_domain", "").split())
        cleaned["new_family"], cleaned["new_domain"] = family, domain
        if not family:
            return
        if not domain:
            self.add_error("new_domain", "Say which domain the new family belongs to: an existing one or a new name.")
            return
        families = list(Category.objects.exclude(parent=None).values_list("name", flat=True))
        if family.lower() in [f.lower() for f in families]:
            return  # it exists, I will simply use it
        close = similar_names(family, families, max_distance=2)
        if close and not cleaned.get("confirm_new_name"):
            self.add_error(
                "new_family",
                f'A similar family already exists: {", ".join(close)}. Choose it from the list, or tick the box below.',
            )

    def family_to_use(self):
        """The family for the new craft type: the chosen one, a new one, or None."""
        data = self.cleaned_data
        if not data.get("new_family"):
            return data.get("category")
        existing = Category.objects.exclude(parent=None).filter(name__iexact=data["new_family"]).first()
        if existing:
            return existing
        domain = Category.objects.filter(parent=None, name__iexact=data["new_domain"]).first()
        if domain is None:
            domain = Category.objects.create(name=data["new_domain"], parent=None)
        return Category.objects.create(name=data["new_family"], parent=domain)

    def clean(self):
        cleaned = super().clean()
        self.check_new_family(cleaned)
        name = cleaned.get("name", "")
        existing = list(CraftType.objects.values_list("name", flat=True))
        if name and same_name_exists(name, existing):
            self.add_error("name", "This craft type already exists.")
        elif name:
            # FR-2.5: similar names (max 2 letters different) are suggested.
            close = similar_names(name, existing)
            if close and not cleaned.get("confirm_new_name"):
                self.add_error(
                    "name",
                    "Similar types already exist: " + ", ".join(close)
                    + ". Use one of them, or tick the box below if yours is really new.",
                )
        return cleaned


class AttributeDefinitionForm(forms.ModelForm):
    class Meta:
        model = AttributeDefinition
        fields = ["name", "data_type", "unit", "allowed_values", "required", "show_in_caption"]
        widgets = {"allowed_values": forms.Textarea(attrs={"rows": 2})}
        labels = {"show_in_caption": "Show under photo"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        add_bootstrap_classes(self)

    def clean(self):
        cleaned = super().clean()
        data_type = cleaned.get("data_type")
        if data_type == AttributeDefinition.MEASUREMENT and not cleaned.get("unit"):
            # UC-07 alternative flow 3a: a measurement needs a unit.
            self.add_error("unit", "A measurement needs a unit.")
        if data_type != AttributeDefinition.MEASUREMENT:
            # A unit only makes sense for measurements, so I clear it.
            cleaned["unit"] = ""
        if data_type in (AttributeDefinition.SINGLE, AttributeDefinition.MULTIPLE):
            if not cleaned.get("allowed_values", "").strip():
                self.add_error("allowed_values", "Write the allowed values, one per line.")
        return cleaned


# A list of field forms under the craft type form. Three empty rows to start,
# the "Add another field" button adds more in the browser (up to 60), and at
# least one field is required.
AttributeFormSet = forms.inlineformset_factory(
    CraftType,
    AttributeDefinition,
    form=AttributeDefinitionForm,
    extra=3,
    min_num=1,
    validate_min=True,
    max_num=60,
    can_delete=False,
)


class CommentForm(forms.ModelForm):
    """One text box under the entry (FR-8.1)."""

    class Meta:
        model = Comment
        fields = ["text"]
        labels = {"text": "Your comment"}
        widgets = {"text": forms.Textarea(attrs={"rows": 2, "maxlength": 500})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        add_bootstrap_classes(self)

    def clean_text(self):
        # A comment with only spaces is empty, so I do not save it.
        text = self.cleaned_data["text"].strip()
        if not text:
            raise forms.ValidationError("The comment is empty.")
        return text


class ReportForm(forms.Form):
    """
    The user picks a reason from a list (FR-7.1) and can explain what exactly
    is wrong. The text box was asked for in the user tests and in the demo.
    """

    reason = forms.ChoiceField(choices=Report.REASONS, widget=forms.RadioSelect)
    details = forms.CharField(
        required=False,
        max_length=500,
        label="What exactly is wrong? (optional)",
        widget=forms.Textarea(
            attrs={
                "rows": 3,
                "maxlength": 500,
                "placeholder": "For example: the story says the maker is the grandmother, but Made by says a workshop.",
            }
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        add_bootstrap_classes(self)


class FilterForm(forms.Form):
    """
    Search and filter (FR-6.2, FR-6.3). When a craft type is chosen, I add a
    filter for each of its fields: a min and max for measurements, and a
    list for choices.
    """

    q = forms.CharField(required=False, label="Keyword")
    craft_type = forms.ModelChoiceField(
        queryset=CraftType.objects.all(), required=False, empty_label="All craft types"
    )
    color = forms.ModelChoiceField(queryset=Color.objects.all(), required=False, empty_label="Any color")
    tag = forms.CharField(required=False, widget=forms.HiddenInput)
    # Location search (demo feedback): a place name, or an area of the map.
    place = forms.CharField(
        required=False,
        label="Place",
        widget=forms.TextInput(attrs={"placeholder": "Kayseri, Anatolia..."}),
    )
    # What the parts of an object are made of and made with.
    material = forms.CharField(required=False, label="Material of a part", widget=forms.TextInput(attrs={"list": "material-names"}))
    technique = forms.CharField(required=False, label="Technique of a part", widget=forms.TextInput(attrs={"list": "technique-names"}))
    tool = forms.CharField(required=False, label="Tool", widget=forms.TextInput(attrs={"list": "tool-names"}))
    # "south,west,north,east", filled in by "Search this area" on the map.
    area = forms.CharField(required=False, widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.attribute_filters = []
        craft_type = None
        if self.is_bound and self.data.get("craft_type"):
            craft_type = CraftType.objects.filter(pk=self.data.get("craft_type")).first()

        if craft_type:
            for d in craft_type.attributes.all():
                if d.data_type == AttributeDefinition.MEASUREMENT:
                    self.fields[f"min_{d.id}"] = DecimalCommaField(required=False, label=f"{d.name} from")
                    self.fields[f"max_{d.id}"] = DecimalCommaField(required=False, label="to")
                    # The default unit of the field comes first in the list, so
                    # it is the one selected when the user has not chosen yet.
                    units = [d.unit] + [u for u in units_like(d.unit) if u != d.unit]
                    self.fields[f"unit_{d.id}"] = forms.ChoiceField(
                        choices=[(u, u) for u in units], required=False, label="unit"
                    )
                    self.attribute_filters.append((d, "measurement"))
                elif d.data_type == AttributeDefinition.PERIOD:
                    self.fields[f"pmin_{d.id}"] = forms.IntegerField(required=False, label=f"{d.name} from year")
                    self.fields[f"pmax_{d.id}"] = forms.IntegerField(required=False, label="to year")
                    self.attribute_filters.append((d, "period"))
                elif d.data_type == AttributeDefinition.YES_NO:
                    self.fields[f"val_{d.id}"] = forms.ChoiceField(
                        choices=[("", "Any"), ("Yes", "Yes"), ("No", "No")], required=False, label=d.name
                    )
                    self.attribute_filters.append((d, "choice"))
                elif d.data_type in (AttributeDefinition.SINGLE, AttributeDefinition.MULTIPLE):
                    choices = [("", "Any")] + [(c, c) for c in d.choices_list()]
                    self.fields[f"val_{d.id}"] = forms.ChoiceField(choices=choices, required=False, label=d.name)
                    self.attribute_filters.append((d, "choice"))
        add_bootstrap_classes(self)

    def clean_area(self):
        text = self.cleaned_data.get("area", "")
        if not text:
            return None
        try:
            south, west, north, east = [float(x) for x in text.split(",")]
        except ValueError:
            raise forms.ValidationError("The map area is not valid.")
        if not (-90 <= south <= north <= 90 and -180 <= west <= 180 and -180 <= east <= 180):
            raise forms.ValidationError("The map area is not valid.")
        return (south, west, north, east)

    def filter_rows(self):
        """Ready to show rows for the template: (definition, kind, fields...)."""
        rows = []
        for d, kind in self.attribute_filters:
            if kind == "measurement":
                rows.append((d, kind, [self[f"min_{d.id}"], self[f"max_{d.id}"], self[f"unit_{d.id}"]]))
            elif kind == "period":
                rows.append((d, kind, [self[f"pmin_{d.id}"], self[f"pmax_{d.id}"]]))
            else:
                rows.append((d, kind, [self[f"val_{d.id}"]]))
        return rows
