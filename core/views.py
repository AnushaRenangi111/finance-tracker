import calendar as cal_module
from datetime import date
from decimal import Decimal
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.db.models import Sum, Case, When, DecimalField
from django.views import View
from core.models import Entry
from .forms import EntryForm


class RegisterView(View):
    def get(self, request):
        form = UserCreationForm()
        return render(request, 'core/register.html', {'form': form})

    def post(self, request):
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('/dashboard/')
        return render(request, 'core/register.html', {'form': form})


@method_decorator(login_required, name='dispatch')
class DashboardView(View):
    def get(self, request):
        today = date.today()
        total_spent = Entry.objects.filter(
            user=request.user,
            date__year=today.year,
            date__month=today.month,
            type='spent'
        ).aggregate(total=Sum('amount'))['total'] or 0

        return render(request, 'core/dashboard.html', {
            'total_spent': total_spent,
            'current_month': today.strftime('%B %Y'),
            'current_year': today.year,
            'current_month_num': today.month,
        })


@method_decorator(login_required, name='dispatch')
class CalendarView(View):
    def get(self, request):
        view_type = request.GET.get('view', 'month')
        today = date.today()

        if view_type == 'month':
            period = request.GET.get('period', today.strftime('%Y-%m'))
            year, month = map(int, period.split('-'))
            return self._month_view(request, year, month)
        elif view_type == 'week':
            week_param = request.GET.get('week', 'current')
            year = int(request.GET.get('year', today.year))
            month = int(request.GET.get('month', today.month))
            if week_param == 'current':
                week_num = self._current_week_num(today)
            else:
                week_num = int(week_param)
            return self._week_view(request, year, month, week_num)
        elif view_type == 'day':
            day_str = request.GET.get('date', today.strftime('%Y-%m-%d'))
            day_date = date.fromisoformat(day_str)
            return self._day_view(request, day_date)

    def _get_day_net(self, request, year, month):
        """Returns dict of {date: net_amount} for all days that have entries."""
        entries = Entry.objects.filter(
            user=request.user,
            date__year=year,
            date__month=month
        ).values('date', 'type').annotate(total=Sum('amount'))

        day_net = {}
        for e in entries:
            d = e['date']
            if d not in day_net:
                day_net[d] = Decimal('0')
            if e['type'] == 'income':
                day_net[d] += e['total']
            else:
                day_net[d] -= e['total']
        return day_net

    def _month_view(self, request, year, month):
        cal = cal_module.Calendar(firstweekday=6)  # Sunday first
        month_days = cal.monthdatescalendar(year, month)
        day_net = self._get_day_net(request, year, month)

        weeks = []
        for week in month_days:
            week_data = []
            for d in week:
                net = day_net.get(d) if d.month == month else None
                week_data.append({
                    'date': d,
                    'in_month': d.month == month,
                    'net': net,
                    'is_today': d == date.today(),
                })
            weeks.append(week_data)

        month_name = date(year, month, 1).strftime('%B %Y')
        return render(request, 'core/calendar_month.html', {
            'weeks': weeks,
            'month_name': month_name,
            'year': year,
            'month': month,
            'prev_month': self._prev_month(year, month),
            'next_month': self._next_month(year, month),
        })

    def _week_view(self, request, year, month, week_num):
        cal = cal_module.Calendar(firstweekday=6)
        month_weeks = cal.monthdatescalendar(year, month)
        idx = min(week_num - 1, len(month_weeks) - 1)
        week_days = month_weeks[idx]

        day_net = {}
        for d in week_days:
            entries = Entry.objects.filter(user=request.user, date=d).values('type').annotate(total=Sum('amount'))
            net = Decimal('0')
            has_entries = False
            for e in entries:
                has_entries = True
                if e['type'] == 'income':
                    net += e['total']
                else:
                    net -= e['total']
            day_net[d] = net if has_entries else None

        week_data = [{'date': d, 'net': day_net.get(d), 'is_today': d == date.today()} for d in week_days]
        total_weeks = len(month_weeks)
        return render(request, 'core/calendar_week.html', {
            'week_data': week_data,
            'week_num': week_num,
            'total_weeks': total_weeks,
            'year': year,
            'month': month,
            'month_name': date(year, month, 1).strftime('%B %Y'),
        })

    def _day_view(self, request, day_date):
        entries = Entry.objects.filter(user=request.user, date=day_date)
        return render(request, 'core/calendar_day.html', {
            'day_date': day_date,
            'entries': entries,
        })

    def _current_week_num(self, today):
        cal = cal_module.Calendar(firstweekday=6)
        month_weeks = cal.monthdatescalendar(today.year, today.month)
        for i, week in enumerate(month_weeks):
            if today in week:
                return i + 1
        return 1

    def _prev_month(self, year, month):
        if month == 1:
            return date(year - 1, 12, 1).strftime('%Y-%m')
        return date(year, month - 1, 1).strftime('%Y-%m')

    def _next_month(self, year, month):
        if month == 12:
            return date(year + 1, 1, 1).strftime('%Y-%m')
        return date(year, month + 1, 1).strftime('%Y-%m')


@method_decorator(login_required, name='dispatch')
class DayPopupView(View):
    def get(self, request, date_str):
        try:
            day_date = date.fromisoformat(date_str)
        except ValueError:
            return HttpResponse('Invalid date', status=400)
        entries = Entry.objects.filter(user=request.user, date=day_date)
        return render(request, 'core/day_popup.html', {
            'entries': entries,
            'day_date': day_date,
        })


@method_decorator(login_required, name='dispatch')
class GetAddFormView(View):
    def get(self, request):
        date_str = request.GET.get('date', '')
        form = EntryForm()
        return render(request, 'core/entry_form.html', {
            'form': form,
            'date_str': date_str,
            'form_action': '/entries/add/',
        })


@method_decorator(login_required, name='dispatch')
class AddEntryView(View):
    def post(self, request):
        date_str = request.POST.get('date', '')
        form = EntryForm(request.POST)
        if form.is_valid():
            entry = form.save(commit=False)
            entry.user = request.user
            try:
                entry.date = date.fromisoformat(date_str)
            except ValueError:
                return HttpResponse('Invalid date', status=400)
            entry.save()

            # Recalculate net for this day
            entries_day = Entry.objects.filter(user=request.user, date=entry.date)
            net = Decimal('0')
            has_entries = False
            for e in entries_day:
                has_entries = True
                if e.type == 'income':
                    net += e.amount
                else:
                    net -= e.amount

            # Return updated popup entry list + OOB updated calendar cell
            all_entries = Entry.objects.filter(user=request.user, date=entry.date)
            cell_id = f"cell-{entry.date.strftime('%Y-%m-%d')}"
            return render(request, 'core/add_entry_response.html', {
                'entries': all_entries,
                'day_date': entry.date,
                'net': net,
                'has_entries': has_entries,
                'cell_id': cell_id,
            })
        else:
            return render(request, 'core/entry_form.html', {
                'form': form,
                'date_str': date_str,
                'form_action': '/entries/add/',
            })


@method_decorator(login_required, name='dispatch')
class EditEntryView(View):
    def get(self, request, entry_id):
        entry = get_object_or_404(Entry, id=entry_id, user=request.user)
        form = EntryForm(instance=entry)
        return render(request, 'core/entry_form.html', {
            'form': form,
            'date_str': entry.date.strftime('%Y-%m-%d'),
            'form_action': f'/entries/edit/{entry_id}/',
            'entry_id': entry_id,
            'cancel_target': f'entry-row-{entry_id}',
        })

    def post(self, request, entry_id):
        entry = get_object_or_404(Entry, id=entry_id, user=request.user)
        form = EntryForm(request.POST, instance=entry)
        if form.is_valid():
            entry = form.save()

            # Recalculate net for this day
            entries_day = Entry.objects.filter(user=request.user, date=entry.date)
            net = Decimal('0')
            has_entries = False
            for e in entries_day:
                has_entries = True
                if e.type == 'income':
                    net += e.amount
                else:
                    net -= e.amount

            cell_id = f"cell-{entry.date.strftime('%Y-%m-%d')}"
            return render(request, 'core/entry_row.html', {
                'entry': entry,
                'net': net,
                'has_entries': has_entries,
                'cell_id': cell_id,
                'day_date': entry.date,
            })
        else:
            return render(request, 'core/entry_form.html', {
                'form': form,
                'date_str': entry.date.strftime('%Y-%m-%d'),
                'form_action': f'/entries/edit/{entry_id}/',
                'entry_id': entry_id,
                'cancel_target': f'entry-row-{entry_id}',
            })


@method_decorator(login_required, name='dispatch')
class DeleteEntryView(View):
    def post(self, request, entry_id):
        entry = get_object_or_404(Entry, id=entry_id, user=request.user)
        day_date = entry.date
        entry.delete()

        # Recalculate net for this day
        entries_day = Entry.objects.filter(user=request.user, date=day_date)
        net = Decimal('0')
        has_entries = False
        for e in entries_day:
            has_entries = True
            if e.type == 'income':
                net += e.amount
            else:
                net -= e.amount

        all_entries = Entry.objects.filter(user=request.user, date=day_date)
        cell_id = f"cell-{day_date.strftime('%Y-%m-%d')}"
        return render(request, 'core/add_entry_response.html', {
            'entries': all_entries,
            'day_date': day_date,
            'net': net,
            'has_entries': has_entries,
            'cell_id': cell_id,
        })


@method_decorator(login_required, name='dispatch')
class GetEntryRowView(View):
    def get(self, request, entry_id):
        entry = get_object_or_404(Entry, id=entry_id, user=request.user)
        return render(request, 'core/entry_row_only.html', {'entry': entry})
