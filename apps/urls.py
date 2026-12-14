
from django.urls import path
from . import views

urlpatterns = [

    # Stock Price API
    path(
        'stocks/',
        views.StockPriceListAPIView.as_view(),
        name='stock-list'
    ),

    # Prediction Page
    path(
        'prediction/',
        views.prediction_page,
        name='prediction'
    ),

    # Random Forest ML Prediction API
    path(
        'ml-prediction/',
        views.ml_prediction,
        name='ml_prediction'
    ),

    # Feedback Submit
    path(
        'feedback/',
        views.feedback_submit,
        name='feedback-submit'
    ),

]
