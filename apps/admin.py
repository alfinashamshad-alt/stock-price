from django.contrib import admin
from .models import StockPrice, Feedback

@admin.register(StockPrice)
class StockPriceAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'company_name',
        'date',
        'open_price',
        'high_price',
        'low_price',
        'close_price',
        'volume',
    )

    search_fields = ('company_name',)

    list_filter = ('company_name', 'date')

    ordering = ('-date',)

    list_per_page = 10

    date_hierarchy = 'date'


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'rating',
        'message',
        'created_at',
    )

    search_fields = ('message',)

    list_filter = ('rating', 'created_at')

    ordering = ('-created_at',)

    list_per_page = 10


admin.site.site_header = "StockVision Administration"
admin.site.site_title = "StockVision Admin"
admin.site.index_title = "StockVision Dashboard"