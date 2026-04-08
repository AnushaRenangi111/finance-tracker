from django import forms
from .models import Entry
from decimal import Decimal


class EntryForm(forms.ModelForm):
    class Meta:
        model = Entry
        fields = ['description', 'amount', 'type']
        widgets = {
            'description': forms.TextInput(attrs={'placeholder': 'Description', 'style': 'width:100%;'}),
            'amount': forms.NumberInput(attrs={'placeholder': 'Amount', 'min': '0.01', 'step': '0.01', 'style': 'width:100%;'}),
            'type': forms.Select(attrs={'style': 'width:100%;'}),
        }

    def clean_amount(self):
        amount = self.cleaned_data.get('amount')
        if amount is None or amount <= Decimal('0'):
            raise forms.ValidationError('Please enter a positive number.')
        return amount
