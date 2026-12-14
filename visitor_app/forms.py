from django import forms
from django.utils import timezone
from .models import Visitor


class VisitorForm(forms.ModelForm):

    class Meta:
        model = Visitor
        fields = [
            'name',
            'mobile',
            'email',
            'address',
            'visit_purpose',
            'event',
            'host_name',
            'visit_date'
        ]

        widgets = {
            'event': forms.Select(attrs={'class': 'form-control'}),
            'visit_date': forms.DateInput(attrs={'type': 'date'}),
            'address': forms.Textarea(attrs={'rows': 3})
        }

        labels = {
            'name': 'Full Name',
            'mobile': 'Mobile Number',
            'email': 'Email Address',
            'address': 'Residential Address',
            'visit_purpose': 'Purpose of Visit',
            'event': 'Select Event',
            'host_name': 'Person to Meet',
            'visit_date': 'Date of Visit'
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        today = timezone.localdate()

        self.fields['event'].required = True

        self.fields['event'].queryset = (
            self.fields['event'].queryset.filter(end_date__gte=today)
        )

    def clean(self):
        cleaned_data = super().clean()

        event = cleaned_data.get('event')
        visit_date = cleaned_data.get('visit_date')

        if event and visit_date:

            if visit_date < event.start_date:
                self.add_error(
                    'visit_date',
                    'Visit date cannot be before the event starts.'
                )

            elif visit_date > event.end_date:
                self.add_error(
                    'visit_date',
                    'Visit date cannot be after the event ends.'
                )

        return cleaned_data


class OTPVerificationForm(forms.Form):

    otp = forms.CharField(
        max_length=6,
        min_length=6,
        label="Enter 6-Digit OTP",
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter your OTP',
            'maxlength': '6',
            'autocomplete': 'one-time-code',
            'class': 'form-control'
        })
    )

    def clean_otp(self):
        otp = self.cleaned_data['otp']

        if not otp.isdigit():
            raise forms.ValidationError(
                "OTP must contain only numbers."
            )

        return otp
    