
import json

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.views.decorators.cache import never_cache
from django.utils.http import url_has_allowed_host_and_scheme
from django.http import JsonResponse

from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication

from .models import StockPrice, Feedback
from .serializers import StockPriceSerializer

from .ml_predictor import train_and_predict, get_stock_data


# =====================================
# HOME PAGE
# =====================================

@never_cache
@login_required(login_url='login')
def home(request):
    return render(request, 'app/home.html')


# =====================================
# ABOUT PAGE
# =====================================

@never_cache
@login_required(login_url='login')
def about(request):
    return render(request, 'app/about.html')


# =====================================
# REGISTER PAGE
# =====================================

@never_cache
def register(request):

    if request.user.is_authenticated:
        return redirect('home')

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

        if User.objects.filter(username__iexact=username).exists():
            messages.error(request, "Username already exists!")
            return redirect('register')

        if User.objects.filter(email__iexact=email).exists():
            messages.error(request, "Email already exists!")
            return redirect('register')

        try:

            new_user = User.objects.create_user(
                username=username,
                email=email,
                password=password
            )

            auth_login(
                request,
                new_user,
                backend='django.contrib.auth.backends.ModelBackend'
            )

            messages.success(
                request,
                "Welcome to StockVision! Your account was created successfully."
            )

            return redirect('home')

        except Exception:

            messages.error(
                request,
                "Registration failed. Please try again."
            )

            return redirect('register')

    return render(request, 'app/register.html')


# =====================================
# LOGIN PAGE
# =====================================

@never_cache
def login_view(request):

    if request.user.is_authenticated:
        return redirect('home')

    next_url = request.POST.get('next') or request.GET.get('next', '')

    if request.method == "POST":

        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        if not username or not password:

            messages.error(request, "Please enter username and password.")

            return render(
                request,
                'app/login.html',
                {'next': next_url}
            )

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            auth_login(request, user)

            if user.is_staff:
                return redirect('/admin/')

            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure()
            ):
                return redirect(next_url)

            return redirect('home')

        messages.error(request, "Invalid username or password!")

    return render(
        request,
        'app/login.html',
        {'next': next_url}
    )


# =====================================
# DASHBOARD PAGE
# =====================================

@never_cache
@login_required(login_url='login')
def dashboard(request):
    return render(request, 'app/dashboard.html')


# =====================================
# STOCK DATA PAGE
# =====================================

@never_cache
@login_required(login_url='login')
def stock_data_page(request):
    return render(request, 'app/stock_data.html')


# =====================================
# STOCK ANALYSIS PAGE
# =====================================

@never_cache
@login_required(login_url='login')
def stock_analysis_page(request):
    return render(request, 'app/stock_analysis.html')


# =====================================
# STOCK PREDICTION PAGE
# RANDOM FOREST + PARQUET DATASET
# =====================================

@never_cache
@login_required(login_url='login')
def prediction_page(request):

    result = None
    error = None

    current_price = None
    prediction_days = None

    candlestick_data = []
    volume_data = []
    prediction_data = []

    ml_metrics = None

    # COMPANY LIST
    companies = [
        'Apple',
        'Microsoft',
        'Google',
        'Amazon',
        'Tesla',
        'Nvidia',
        'Meta'
    ]

    # SELECT COMPANY
    if request.method == "POST":

        company = request.POST.get(
            "company",
            ""
        ).strip()

    else:

        company = companies[0]

    # LOAD HISTORICAL PARQUET DATA
    if company:

        try:

            dates, ohlcv, ticker = get_stock_data(company)

            # OHLCV:
            # 0 = OPEN
            # 1 = HIGH
            # 2 = LOW
            # 3 = CLOSE
            # 4 = VOLUME

            for i in range(len(dates)):

                open_price = float(ohlcv[i][0])
                high_price = float(ohlcv[i][1])
                low_price = float(ohlcv[i][2])
                close_price = float(ohlcv[i][3])
                volume = float(ohlcv[i][4])

                date_label = dates[i].strftime("%Y-%m-%d")

                # CANDLE COLOR
                candle_color = (
                    "#00e6a0"
                    if close_price >= open_price
                    else "#ff5252"
                )

                # CANDLESTICK DATA
                candlestick_data.append({

                    "time": date_label,
                    "open": open_price,
                    "high": high_price,
                    "low": low_price,
                    "close": close_price,
                    "color": candle_color

                })

                # VOLUME DATA
                volume_data.append({

                    "time": date_label,
                    "value": volume,
                    "color": candle_color

                })

        except Exception as e:

            error = "Dataset loading failed: " + str(e)

        # RANDOM FOREST PREDICTION
        if request.method == "POST" and not error:

            try:

                day = int(
                    request.POST.get("day", "1")
                )

                if day not in [1, 7, 15, 30]:

                    raise ValueError(
                        "Please select 1, 7, 15 or 30 days."
                    )

                # TRAIN AND PREDICT
                ml_result = train_and_predict(
                    company,
                    prediction_days=day
                )

                current_price = float(
                    ml_result["last_close"]
                )

                result = float(
                    ml_result["predicted_price"]
                )

                prediction_days = day

                # BLUE PREDICTION LINE START
                prediction_data.append({

                    "time": ml_result["last_date"],
                    "value": current_price

                })

                # FUTURE PREDICTION VALUES
                for item in ml_result["predictions"]:

                    prediction_data.append({

                        "time": item["date"],
                        "value": float(item["price"])

                    })

                # MODEL EVALUATION
                ml_metrics = {

                    "algorithm": ml_result["algorithm"],
                    "mae": ml_result["mae"],
                    "rmse": ml_result["rmse"],
                    "training_records": ml_result["training_records"],
                    "testing_records": ml_result["testing_records"],
                    "total_records": ml_result["total_records"],
                    "ticker": ml_result["ticker"]

                }

            except (ValueError, TypeError, KeyError) as e:

                error = str(e)

            except Exception as e:

                error = (
                    "Machine Learning prediction failed: "
                    + str(e)
                )

    # CHART CHECK
    has_chart_data = len(candlestick_data) > 0

    # RENDER PAGE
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
            'ml_metrics': ml_metrics,

        }
    )


# =====================================
# ML PREDICTION API
# =====================================

@never_cache
@login_required(login_url='login')
def ml_prediction(request):

    if request.method != "GET":

        return JsonResponse(
            {"error": "GET method required"},
            status=405
        )

    company = request.GET.get(
        "company",
        ""
    ).strip()

    if not company:

        return JsonResponse(
            {"error": "Please enter a company name."},
            status=400
        )

    try:

        result = train_and_predict(company)

        return JsonResponse({

            "success": True,
            "result": result

        })

    except Exception as e:

        return JsonResponse({

            "success": False,
            "error": str(e)

        }, status=400)


# =====================================
# LOGOUT
# =====================================

@require_POST
@login_required(login_url='login')
@never_cache
def logout_view(request):

    auth_logout(request)

    messages.success(
        request,
        "You have logged out successfully."
    )

    return redirect('login')


# =====================================
# STOCK PRICE API
# =====================================

class StockPriceListAPIView(generics.ListCreateAPIView):

    queryset = StockPrice.objects.all()

    serializer_class = StockPriceSerializer

    authentication_classes = [SessionAuthentication]

    permission_classes = [IsAuthenticated]


# =====================================
# FEEDBACK SUBMIT
# =====================================

@require_POST
@login_required(login_url='login')
def feedback_submit(request):

    rating = request.POST.get('rating')

    feedback_message = request.POST.get(
        'message',
        ''
    ).strip()

    if not rating:

        messages.error(
            request,
            "Please select a rating."
        )

        return redirect('home')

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

        messages.error(
            request,
            "Invalid rating."
        )

    return redirect('home')
