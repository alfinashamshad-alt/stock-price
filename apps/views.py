
import json
from datetime import timedelta

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.views.decorators.http import require_POST

from rest_framework import generics

from .models import StockPrice, Feedback
from .serializers import StockPriceSerializer
from .model import StockPredictionModel


# Home Page
def home(request):
    return render(request, 'app/home.html')


# Register Page
def register(request):

    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == "POST":

        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if not username or not email or not password or not confirm_password:
            messages.error(request, "Please fill all fields.")
            return redirect('register')

        if password != confirm_password:
            messages.error(request, "Passwords do not match!")
            return redirect('register')

        if len(password) < 8:
            messages.error(request, "Password must contain at least 8 characters.")
            return redirect('register')

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists!")
            return redirect('register')

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already exists!")
            return redirect('register')

        User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        messages.success(request, "Account created successfully! Please login.")
        return redirect('login')

    return render(request, 'app/register.html')


# Login Page
def login_view(request):

    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == "POST":

        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            auth_login(request, user)

            if user.is_staff:
                return redirect('/admin/')

            return redirect('dashboard')

        messages.error(request, "Invalid username or password!")

    return render(request, 'app/login.html')


# Dashboard Page
@login_required(login_url='login')
def dashboard(request):
    return render(request, 'app/dashboard.html')


# Stock Data Page
@login_required(login_url='login')
def stock_data_page(request):
    return render(request, 'app/stock_data.html')


# Stock Analysis Page
@login_required(login_url='login')
def stock_analysis_page(request):
    return render(request, 'app/stock_analysis.html')


# Stock Prediction Page
@login_required(login_url='login')
def prediction_page(request):

    result = None
    error = None
    current_price = None
    prediction_days = None

    candlestick_data = []
    volume_data = []
    prediction_data = []

    companies = list(
        StockPrice.objects.values_list(
            'company_name',
            flat=True
        ).distinct()
    )

    if request.method == "POST":
        company = request.POST.get("company", "").strip()
    else:
        company = companies[0] if companies else ""

    if company:

        stocks = StockPrice.objects.filter(
            company_name__iexact=company
        ).order_by('date')

        stock_records = list(stocks)

        for stock in stock_records:

            open_price = float(stock.open_price)
            high_price = float(stock.high_price)
            low_price = float(stock.low_price)
            close_price = float(stock.close_price)

            date_label = stock.date.strftime("%Y-%m-%d")

            candlestick_data.append({
                "time": date_label,
                "open": open_price,
                "high": high_price,
                "low": low_price,
                "close": close_price
            })

            volume_data.append({
                "time": date_label,
                "value": float(stock.volume or 0),
                "color": (
                    "#00e6a0"
                    if close_price >= open_price
                    else "#ff4d88"
                )
            })

        if request.method == "POST":

            try:

                if not company:
                    raise ValueError("Please select a company.")

                day = int(request.POST.get("day", "7"))

                if day < 1 or day > 30:
                    raise ValueError(
                        "Please select a prediction period between 1 and 30 days."
                    )

                if len(stock_records) < 2:
                    raise ValueError(
                        "At least 2 stock records are required for prediction."
                    )

                prices = [
                    float(stock.close_price)
                    for stock in stock_records
                ]

                current_price = prices[-1]
                prediction_days = day

                prediction_model = StockPredictionModel()
                prediction_model.train(prices)

                last_date = stock_records[-1].date

                prediction_data.append({
                    "time": last_date.strftime("%Y-%m-%d"),
                    "value": current_price
                })

                for future_day in range(1, day + 1):

                    future_price = prediction_model.predict(
                        len(prices) - 1 + future_day
                    )

                    future_date = last_date + timedelta(
                        days=future_day
                    )

                    prediction_data.append({
                        "time": future_date.strftime("%Y-%m-%d"),
                        "value": round(float(future_price), 2)
                    })

                result = prediction_data[-1]["value"]

            except (ValueError, TypeError) as e:
                error = str(e)

            except Exception:
                error = (
                    "Prediction failed. Please check your stock data and try again."
                )

    has_chart_data = len(candlestick_data) > 0

    return render(
        request,
        'app/prediction.html',
        {
            'companies': companies,
            'result': result,
            'error': error,
            'selected_company': company,
            'current_price': current_price,
            'prediction_days': prediction_days,
            'candlestick_data': json.dumps(candlestick_data),
            'volume_data': json.dumps(volume_data),
            'prediction_data': json.dumps(prediction_data),
            'has_chart_data': has_chart_data,
        }
    )


# Logout
def logout_view(request):

    auth_logout(request)

    messages.success(
        request,
        "You have logged out successfully."
    )

    return redirect('home')


# Stock Price API
class StockPriceListAPIView(generics.ListCreateAPIView):

    queryset = StockPrice.objects.all()
    serializer_class = StockPriceSerializer


# Feedback Submit
@require_POST
def feedback_submit(request):

    rating = request.POST.get('rating')
    feedback_message = request.POST.get('message', '').strip()

    if not rating:
        messages.error(request, "Please select a rating.")
        return redirect('/')

    try:

        rating = int(rating)

        if rating < 1 or rating > 5:
            raise ValueError

        Feedback.objects.create(
            rating=rating,
            message=feedback_message
        )

        messages.success(
            request,
            "Thank you for your feedback!"
        )

    except (ValueError, TypeError):
        messages.error(request, "Invalid rating.")

    return redirect('/')
