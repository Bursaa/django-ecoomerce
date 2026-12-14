from django import forms


class MyForm(forms.Form):
    codes = {}
    multiple = {}

    def __init__(self, *args, **kwargs):
        form_data = kwargs.pop('form_data', [])
        super(MyForm, self).__init__(*args, **kwargs)

        for field_data in form_data:
            field_name = field_data['label']
            self.codes[field_name] = field_data['code']
            self.multiple[field_name] = field_data['multiple']
            field_numeric = field_data['numeric']
            field_values = field_data['values']
            field_restrictions = field_data['restrictions']
            min_value = field_restrictions.get('min')
            max_value = field_restrictions.get('max')

            if len(field_values) > 0:
                # Tworzenie pola z wyborem z dostępnych wartości
                self.fields[field_name] = forms.ChoiceField(
                    label=field_name,
                    choices=[(value['code'], value['label']) for value in field_values],
                    widget=forms.Select(attrs={'class': 'form-control'}),
                    required=True
                )
            elif not field_numeric:
                # Tworzenie pola tekstowego z ograniczeniami min i max
                min_value = field_restrictions.get('min')
                max_value = field_restrictions.get('max')

                self.fields[field_name] = forms.CharField(
                    label=field_name + " ( " + str(min_value) + "-" + str(max_value) + " znaków)",
                    widget=forms.TextInput(attrs={'class': 'form-control'}),
                    required=True,
                    min_length=min_value,
                    max_length=max_value,
                )
            elif field_numeric:
                # Tworzenie pola numerycznego z ograniczeniami min i max
                self.fields[field_name] = forms.IntegerField(
                    label=field_name + " ( " + str(min_value) + "-" + str(max_value) + " )",
                    widget=forms.NumberInput(attrs={'class': 'form-control'}),
                    required=True,
                    min_value=min_value,
                    max_value=max_value
                )