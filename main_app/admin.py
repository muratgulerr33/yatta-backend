from django.contrib import admin
from .models import (
    Service, Listing, ListingMedia, BookingProduct, BookingSlot, BookingOrder,
    PartnerProfile, MemberProfile, ProductCategory, ProductType, Product, Resource, AvailabilitySlot,
    PriceRule, Customer, Policy, Addon, Booking, BookingAddon
)

@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("title", "price")
    search_fields = ("title",)
    ordering = ("title",)

# Register your models here.

class ListingMediaInline(admin.TabularInline):
    model = ListingMedia
    extra = 1
    fields = ("image", "is_cover", "order", "created_at")
    readonly_fields = ("created_at", "updated_at")

@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "owner", "status", "boat_type", "location_province", "year_built", "price", "price_on_request", "currency", "updated_at")
    search_fields = ("title", "slug", "owner__username", "brand_name", "model_name", "location_province", "location_district")
    list_filter = ("status", "currency", "boat_type", "hull_type", "seller_type", "price_on_request")
    autocomplete_fields = ("owner",)
    inlines = [ListingMediaInline]
    readonly_fields = ("category_key", "created_at", "updated_at")
    fieldsets = (
        ("Sistem Bilgileri", {
            "fields": ("category_key", "category_label", "country_code", "status")
        }),
        ("Temel Bilgiler", {
            "fields": ("owner", "title", "slug", "description")
        }),
        ("Fiyat Bilgileri", {
            "fields": ("price", "currency", "price_on_request")
        }),
        ("Tür & Konum", {
            "fields": ("boat_type", "location_province", "location_district")
        }),
        ("Tekne Kimlik", {
            "fields": ("year_built", "brand_name", "model_name", "country_of_registry")
        }),
        ("Boyut & Kapasite", {
            "fields": ("length_m", "beam_m", "capacity_people", "cabin_count")
        }),
        ("Gövde & Ruhsat", {
            "fields": ("hull_type", "license_type")
        }),
        ("Motor Bilgileri", {
            "fields": ("engine_count", "fuel_type", "engine_info_note")
        }),
        ("Satıcı Bilgileri", {
            "fields": ("seller_type", "contact_phone")
        }),
    )

@admin.register(ListingMedia)
class ListingMediaAdmin(admin.ModelAdmin):
    list_display = ("id", "listing", "is_cover", "order", "created_at")
    list_filter = ("is_cover",)
    search_fields = ("listing__title",)
    raw_id_fields = ("listing",)

@admin.register(BookingProduct)
class BookingProductAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "owner", "status", "base_price", "currency", "updated_at")
    search_fields = ("title", "slug", "owner__username")
    list_filter = ("status", "currency")
    autocomplete_fields = ("owner",)

@admin.register(BookingSlot)
class BookingSlotAdmin(admin.ModelAdmin):
    list_display = ("id", "product", "start", "end", "capacity", "remaining", "is_active")
    search_fields = ("product__title",)
    list_filter = ("is_active",)

@admin.register(BookingOrder)
class BookingOrderAdmin(admin.ModelAdmin):
    list_display = ("id", "buyer", "product", "slot", "amount", "currency", "status", "created_at")
    search_fields = ("buyer__username", "product__title")
    list_filter = ("status", "currency")
    autocomplete_fields = ("buyer", "product", "slot")


@admin.register(PartnerProfile)
class PartnerProfileAdmin(admin.ModelAdmin):
    list_display = ("id", "business_name", "user", "city", "district", "sector", "created_at")
    search_fields = ("business_name", "user__username", "user__email", "city", "district")
    list_filter = ("city", "district", "sector", "created_at")
    autocomplete_fields = ("user",)
    readonly_fields = ("slug",)


@admin.register(MemberProfile)
class MemberProfileAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "city", "district", "phone", "created_at")
    search_fields = ("user__email", "user__username", "phone", "city", "district")
    list_filter = ("city", "district", "created_at")
    autocomplete_fields = ("user",)


# ============================================================================
# YENİ BOOKING MODELLERİ İÇİN ADMIN SINIFLARI
# ============================================================================

@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "code", "name", "is_active", "sort_order", "created_at")
    search_fields = ("code", "name")
    list_filter = ("is_active", "created_at")
    ordering = ("sort_order", "name")


@admin.register(ProductType)
class ProductTypeAdmin(admin.ModelAdmin):
    list_display = ("id", "category", "code", "name", "is_active", "created_at")
    search_fields = ("code", "name", "category__name")
    list_filter = ("category", "is_active", "created_at")
    autocomplete_fields = ("category",)


@admin.register(Policy)
class PolicyAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "free_cancel_until_hours", "cancellation_fee_type", "payment_required_percent", "is_active", "created_at")
    search_fields = ("name", "description")
    list_filter = ("is_active", "cancellation_fee_type", "created_at")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "category", "product_type", "owner", "time_model", "base_price", "currency", "is_active", "created_at")
    search_fields = ("title", "slug", "subtitle", "owner__business_name")
    list_filter = ("category", "product_type", "time_model", "capacity_mode", "is_active", "created_at")
    autocomplete_fields = ("category", "product_type", "owner", "policy")
    readonly_fields = ("slug",)


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ("id", "product", "name", "code", "capacity_persons", "status", "created_at")
    search_fields = ("name", "code", "product__title")
    list_filter = ("status", "product__category", "created_at")
    autocomplete_fields = ("product",)


@admin.register(AvailabilitySlot)
class AvailabilitySlotAdmin(admin.ModelAdmin):
    list_display = ("id", "product", "resource", "start_datetime", "end_datetime", "available_units", "status", "created_at")
    search_fields = ("product__title", "resource__name")
    list_filter = ("status", "time_model", "product__category", "created_at")
    autocomplete_fields = ("product", "resource")
    date_hierarchy = "start_datetime"


@admin.register(PriceRule)
class PriceRuleAdmin(admin.ModelAdmin):
    list_display = ("id", "product", "name", "rule_type", "date_from", "date_to", "amount", "is_active", "created_at")
    search_fields = ("name", "product__title")
    list_filter = ("rule_type", "adjustment_type", "is_active", "created_at")
    autocomplete_fields = ("product",)


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("id", "full_name", "email", "phone", "city", "country", "user", "created_at")
    search_fields = ("full_name", "email", "phone", "user__username")
    list_filter = ("country", "city", "created_at")
    autocomplete_fields = ("user",)


@admin.register(Addon)
class AddonAdmin(admin.ModelAdmin):
    list_display = ("id", "product", "name", "price", "price_unit", "is_required", "is_active", "created_at")
    search_fields = ("name", "product__title")
    list_filter = ("is_required", "is_active", "created_at")
    autocomplete_fields = ("product",)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "product", "customer", "start_datetime", "end_datetime", "total_price", "currency", "status", "source", "created_at")
    search_fields = ("product__title", "customer__full_name", "customer__email")
    list_filter = ("status", "source", "time_model", "currency", "product__category", "created_at")
    autocomplete_fields = ("product", "resource", "customer", "policy")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at", "updated_at")


@admin.register(BookingAddon)
class BookingAddonAdmin(admin.ModelAdmin):
    list_display = ("id", "booking", "addon", "quantity", "unit_price", "total_price", "created_at")
    search_fields = ("booking__id", "addon__name")
    list_filter = ("created_at",)
    autocomplete_fields = ("booking", "addon")
