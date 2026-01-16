from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field


class OrderSearchSerializer(serializers.Serializer):
    order_status = serializers.CharField(
        max_length=50,
        required=False,
        default="UNPAID",
        help_text="Order status filter (default: 'UNPAID')"
    )
    sort_order = serializers.CharField(
        max_length=10,
        required=False,
        default="ASC",
        help_text="Sort order ASC/DESC (default: 'ASC')"
    )
    sort_field = serializers.CharField(
        max_length=50,
        required=False,
        default="create_time",
        help_text="Field to sort by (default: 'create_time')"
    )
    shipping_type = serializers.CharField(
        max_length=50,
        required=False,
        default="TIKTOK",
        help_text="Shipping type filter (default: 'TIKTOK')"
    )
    is_buyer_request_cancel = serializers.BooleanField(
        required=False,
        default=False,
        help_text="Filter for buyer cancel requests (default: False)"
    )
    create_time_ge = serializers.IntegerField(
        required=False,
        help_text="Filter orders created after this timestamp"
    )
    create_time_lt = serializers.IntegerField(
        required=False,
        help_text="Filter orders created before this timestamp"
    )
    update_time_ge = serializers.IntegerField(
        required=False,
        help_text="Filter orders updated after this timestamp"
    )
    update_time_lt = serializers.IntegerField(
        required=False,
        help_text="Filter orders updated before this timestamp"
    )
    buyer_user_id = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Filter by buyer user ID"
    )
    warehouse_ids = serializers.ListField(
        child=serializers.CharField(max_length=100),
        required=False,
        help_text="List of warehouse IDs to filter by"
    )


class PackageSerializer(serializers.Serializer):
    id = serializers.CharField(
        max_length=100,
        help_text="Package ID"
    )


class PaymentSerializer(serializers.Serializer):
    currency = serializers.CharField(
        max_length=10,
        help_text="Payment currency"
    )
    sub_total = serializers.CharField(
        max_length=50,
        help_text="Subtotal amount"
    )
    shipping_fee = serializers.CharField(
        max_length=50,
        help_text="Shipping fee amount"
    )
    seller_discount = serializers.CharField(
        max_length=50,
        help_text="Seller discount amount"
    )
    platform_discount = serializers.CharField(
        max_length=50,
        help_text="Platform discount amount"
    )
    total_amount = serializers.CharField(
        max_length=50,
        help_text="Total payment amount"
    )
    original_total_product_price = serializers.CharField(
        max_length=50,
        help_text="Original total product price"
    )
    original_shipping_fee = serializers.CharField(
        max_length=50,
        help_text="Original shipping fee"
    )
    shipping_fee_seller_discount = serializers.CharField(
        max_length=50,
        help_text="Shipping fee seller discount"
    )
    shipping_fee_platform_discount = serializers.CharField(
        max_length=50,
        help_text="Shipping fee platform discount"
    )
    shipping_fee_cofunded_discount = serializers.CharField(
        max_length=50,
        help_text="Shipping fee cofunded discount"
    )
    tax = serializers.CharField(
        max_length=50,
        help_text="Tax amount"
    )
    small_order_fee = serializers.CharField(
        max_length=50,
        help_text="Small order fee"
    )
    shipping_fee_tax = serializers.CharField(
        max_length=50,
        help_text="Shipping fee tax"
    )
    product_tax = serializers.CharField(
        max_length=50,
        help_text="Product tax"
    )
    retail_delivery_fee = serializers.CharField(
        max_length=50,
        help_text="Retail delivery fee"
    )
    buyer_service_fee = serializers.CharField(
        max_length=50,
        help_text="Buyer service fee"
    )
    handling_fee = serializers.CharField(
        max_length=50,
        help_text="Handling fee"
    )
    shipping_insurance_fee = serializers.CharField(
        max_length=50,
        help_text="Shipping insurance fee"
    )
    item_insurance_fee = serializers.CharField(
        max_length=50,
        help_text="Item insurance fee"
    )


class DistrictInfoSerializer(serializers.Serializer):
    address_level_name = serializers.CharField(
        max_length=100,
        help_text="Address level name"
    )
    address_name = serializers.CharField(
        max_length=255,
        help_text="Address name"
    )
    address_level = serializers.CharField(
        max_length=10,
        help_text="Address level"
    )


class DeliveryPreferencesSerializer(serializers.Serializer):
    drop_off_location = serializers.CharField(
        max_length=100,
        help_text="Drop off location preference"
    )


class RecipientAddressSerializer(serializers.Serializer):
    full_address = serializers.CharField(
        max_length=500,
        help_text="Full recipient address"
    )
    phone_number = serializers.CharField(
        max_length=50,
        help_text="Recipient phone number"
    )
    name = serializers.CharField(
        max_length=255,
        help_text="Recipient full name"
    )
    first_name = serializers.CharField(
        max_length=100,
        help_text="Recipient first name"
    )
    last_name = serializers.CharField(
        max_length=100,
        help_text="Recipient last name"
    )
    first_name_local_script = serializers.CharField(
        max_length=100,
        required=False,
        help_text="First name in local script"
    )
    last_name_local_script = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Last name in local script"
    )
    address_detail = serializers.CharField(
        max_length=255,
        help_text="Address detail"
    )
    address_line1 = serializers.CharField(
        max_length=255,
        help_text="Address line 1"
    )
    address_line2 = serializers.CharField(
        max_length=255,
        required=False,
        help_text="Address line 2"
    )
    address_line3 = serializers.CharField(
        max_length=255,
        required=False,
        help_text="Address line 3"
    )
    address_line4 = serializers.CharField(
        max_length=255,
        required=False,
        help_text="Address line 4"
    )
    district_info = DistrictInfoSerializer(
        many=True,
        help_text="District information"
    )
    delivery_preferences = DeliveryPreferencesSerializer(
        required=False,
        help_text="Delivery preferences"
    )
    postal_code = serializers.CharField(
        max_length=20,
        help_text="Postal code"
    )
    region_code = serializers.CharField(
        max_length=10,
        help_text="Region code"
    )
    post_town = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Post town"
    )


class ItemTaxSerializer(serializers.Serializer):
    tax_type = serializers.CharField(
        max_length=50,
        help_text="Tax type"
    )
    tax_amount = serializers.CharField(
        max_length=50,
        help_text="Tax amount"
    )
    tax_rate = serializers.CharField(
        max_length=50,
        help_text="Tax rate"
    )


class CombinedListingSkuSerializer(serializers.Serializer):
    sku_id = serializers.CharField(
        max_length=100,
        help_text="SKU ID"
    )
    sku_count = serializers.IntegerField(
        help_text="SKU count"
    )
    product_id = serializers.CharField(
        max_length=100,
        help_text="Product ID"
    )
    seller_sku = serializers.CharField(
        max_length=255,
        help_text="Seller SKU"
    )


class LineItemSerializer(serializers.Serializer):
    id = serializers.CharField(
        max_length=100,
        help_text="Line item ID"
    )
    sku_id = serializers.CharField(
        max_length=100,
        help_text="SKU ID"
    )
    combined_listing_skus = CombinedListingSkuSerializer(
        many=True,
        required=False,
        help_text="Combined listing SKUs"
    )
    display_status = serializers.CharField(
        max_length=50,
        help_text="Display status"
    )
    product_name = serializers.CharField(
        max_length=255,
        help_text="Product name"
    )
    seller_sku = serializers.CharField(
        max_length=255,
        help_text="Seller SKU"
    )
    sku_image = serializers.URLField(
        help_text="SKU image URL"
    )
    sku_name = serializers.CharField(
        max_length=255,
        help_text="SKU name"
    )
    product_id = serializers.CharField(
        max_length=100,
        help_text="Product ID"
    )
    sale_price = serializers.CharField(
        max_length=50,
        help_text="Sale price"
    )
    platform_discount = serializers.CharField(
        max_length=50,
        help_text="Platform discount"
    )
    seller_discount = serializers.CharField(
        max_length=50,
        help_text="Seller discount"
    )
    sku_type = serializers.CharField(
        max_length=50,
        help_text="SKU type"
    )
    cancel_reason = serializers.CharField(
        max_length=255,
        required=False,
        help_text="Cancel reason"
    )
    original_price = serializers.CharField(
        max_length=50,
        help_text="Original price"
    )
    rts_time = serializers.IntegerField(
        required=False,
        help_text="RTS time timestamp"
    )
    package_status = serializers.CharField(
        max_length=50,
        help_text="Package status"
    )
    currency = serializers.CharField(
        max_length=10,
        help_text="Currency"
    )
    shipping_provider_name = serializers.CharField(
        max_length=255,
        required=False,
        help_text="Shipping provider name"
    )
    cancel_user = serializers.CharField(
        max_length=50,
        required=False,
        help_text="Cancel user"
    )
    shipping_provider_id = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Shipping provider ID"
    )
    is_gift = serializers.BooleanField(
        help_text="Is gift flag"
    )
    item_tax = ItemTaxSerializer(
        many=True,
        required=False,
        help_text="Item tax information"
    )
    tracking_number = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Tracking number"
    )
    package_id = serializers.CharField(
        max_length=100,
        help_text="Package ID"
    )
    retail_delivery_fee = serializers.CharField(
        max_length=50,
        required=False,
        help_text="Retail delivery fee"
    )
    buyer_service_fee = serializers.CharField(
        max_length=50,
        required=False,
        help_text="Buyer service fee"
    )
    small_order_fee = serializers.CharField(
        max_length=50,
        required=False,
        help_text="Small order fee"
    )
    handling_duration_days = serializers.CharField(
        max_length=10,
        required=False,
        help_text="Handling duration in days"
    )
    is_dangerous_good = serializers.BooleanField(
        required=False,
        help_text="Is dangerous good flag"
    )
    needs_prescription = serializers.BooleanField(
        required=False,
        help_text="Needs prescription flag"
    )


class HandlingDurationSerializer(serializers.Serializer):
    days = serializers.CharField(
        max_length=10,
        help_text="Duration in days"
    )
    type = serializers.CharField(
        max_length=50,
        help_text="Duration type"
    )


class OrderSerializer(serializers.Serializer):
    id = serializers.CharField(
        max_length=100,
        help_text="Order ID"
    )
    buyer_message = serializers.CharField(
        max_length=1000,
        required=False,
        help_text="Buyer message"
    )
    cancellation_initiator = serializers.CharField(
        max_length=50,
        required=False,
        help_text="Cancellation initiator"
    )
    shipping_provider_id = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Shipping provider ID"
    )
    create_time = serializers.IntegerField(
        help_text="Create time timestamp"
    )
    shipping_provider = serializers.CharField(
        max_length=255,
        required=False,
        help_text="Shipping provider name"
    )
    packages = PackageSerializer(
        many=True,
        help_text="Order packages"
    )
    payment = PaymentSerializer(
        help_text="Payment information"
    )
    recipient_address = RecipientAddressSerializer(
        help_text="Recipient address information"
    )
    status = serializers.CharField(
        max_length=50,
        help_text="Order status"
    )
    fulfillment_type = serializers.CharField(
        max_length=50,
        help_text="Fulfillment type"
    )
    delivery_type = serializers.CharField(
        max_length=50,
        help_text="Delivery type"
    )
    paid_time = serializers.IntegerField(
        required=False,
        help_text="Paid time timestamp"
    )
    rts_sla_time = serializers.IntegerField(
        required=False,
        help_text="RTS SLA time timestamp"
    )
    tts_sla_time = serializers.IntegerField(
        required=False,
        help_text="TTS SLA time timestamp"
    )
    cancel_reason = serializers.CharField(
        max_length=255,
        required=False,
        help_text="Cancel reason"
    )
    update_time = serializers.IntegerField(
        help_text="Update time timestamp"
    )
    payment_method_name = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Payment method name"
    )
    rts_time = serializers.IntegerField(
        required=False,
        help_text="RTS time timestamp"
    )
    tracking_number = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Tracking number"
    )
    split_or_combine_tag = serializers.CharField(
        max_length=50,
        required=False,
        help_text="Split or combine tag"
    )
    has_updated_recipient_address = serializers.BooleanField(
        required=False,
        help_text="Has updated recipient address flag"
    )
    cancel_order_sla_time = serializers.IntegerField(
        required=False,
        help_text="Cancel order SLA time timestamp"
    )
    warehouse_id = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Warehouse ID"
    )
    request_cancel_time = serializers.IntegerField(
        required=False,
        help_text="Request cancel time timestamp"
    )
    shipping_type = serializers.CharField(
        max_length=50,
        help_text="Shipping type"
    )
    user_id = serializers.CharField(
        max_length=100,
        help_text="User ID"
    )
    seller_note = serializers.CharField(
        max_length=1000,
        required=False,
        help_text="Seller note"
    )
    delivery_sla_time = serializers.IntegerField(
        required=False,
        help_text="Delivery SLA time timestamp"
    )
    is_cod = serializers.BooleanField(
        required=False,
        help_text="Is COD flag"
    )
    delivery_option_id = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Delivery option ID"
    )
    cancel_time = serializers.IntegerField(
        required=False,
        help_text="Cancel time timestamp"
    )
    need_upload_invoice = serializers.CharField(
        max_length=50,
        required=False,
        help_text="Need upload invoice"
    )
    delivery_option_name = serializers.CharField(
        max_length=255,
        required=False,
        help_text="Delivery option name"
    )
    cpf = serializers.CharField(
        max_length=50,
        required=False,
        help_text="CPF"
    )
    line_items = LineItemSerializer(
        many=True,
        help_text="Order line items"
    )
    buyer_email = serializers.EmailField(
        required=False,
        help_text="Buyer email"
    )
    delivery_due_time = serializers.IntegerField(
        required=False,
        help_text="Delivery due time timestamp"
    )
    is_sample_order = serializers.BooleanField(
        required=False,
        help_text="Is sample order flag"
    )
    shipping_due_time = serializers.IntegerField(
        required=False,
        help_text="Shipping due time timestamp"
    )
    collection_due_time = serializers.IntegerField(
        required=False,
        help_text="Collection due time timestamp"
    )
    delivery_option_required_delivery_time = serializers.IntegerField(
        required=False,
        help_text="Delivery option required delivery time timestamp"
    )
    is_on_hold_order = serializers.BooleanField(
        required=False,
        help_text="Is on hold order flag"
    )
    delivery_time = serializers.IntegerField(
        required=False,
        help_text="Delivery time timestamp"
    )
    is_replacement_order = serializers.BooleanField(
        required=False,
        help_text="Is replacement order flag"
    )
    collection_time = serializers.IntegerField(
        required=False,
        help_text="Collection time timestamp"
    )
    replaced_order_id = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Replaced order ID"
    )
    is_buyer_request_cancel = serializers.BooleanField(
        required=False,
        help_text="Is buyer request cancel flag"
    )
    pick_up_cut_off_time = serializers.IntegerField(
        required=False,
        help_text="Pick up cut off time timestamp"
    )
    fast_dispatch_sla_time = serializers.IntegerField(
        required=False,
        help_text="Fast dispatch SLA time timestamp"
    )
    commerce_platform = serializers.CharField(
        max_length=50,
        required=False,
        help_text="Commerce platform"
    )
    order_type = serializers.CharField(
        max_length=50,
        required=False,
        help_text="Order type"
    )
    release_date = serializers.IntegerField(
        required=False,
        help_text="Release date timestamp"
    )
    handling_duration = HandlingDurationSerializer(
        required=False,
        help_text="Handling duration information"
    )
    auto_combine_group_id = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Auto combine group ID"
    )
    cpf_name = serializers.CharField(
        max_length=255,
        required=False,
        help_text="CPF name"
    )
    is_exchange_order = serializers.BooleanField(
        required=False,
        help_text="Is exchange order flag"
    )
    exchange_source_order_id = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Exchange source order ID"
    )
    consultation_id = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Consultation ID"
    )
    fast_delivery_program = serializers.CharField(
        max_length=50,
        required=False,
        help_text="Fast delivery program"
    )
    fulfillment_priority_level = serializers.IntegerField(
        required=False,
        help_text="Fulfillment priority level"
    )
    recommended_shipping_time = serializers.IntegerField(
        required=False,
        help_text="Recommended shipping time timestamp"
    )


class OrderDataSerializer(serializers.Serializer):
    next_page_token = serializers.CharField(
        max_length=255,
        required=False,
        allow_null=True,
        help_text="Token for next page pagination"
    )
    total_count = serializers.IntegerField(
        help_text="Total number of orders"
    )
    orders = OrderSerializer(
        many=True,
        help_text="List of orders"
    )


class OrderSearchResponseSerializer(serializers.Serializer):
    code = serializers.IntegerField(
        help_text="Response code (0 for success)"
    )
    data = OrderDataSerializer(
        help_text="Response data containing orders"
    )
    message = serializers.CharField(
        max_length=255,
        help_text="Response message"
    )
    request_id = serializers.CharField(
        max_length=100,
        help_text="Unique request identifier"
    )


# =============================================================================
# Creator Affiliate Orders Serializers
# =============================================================================

class CreatorAffiliateOrderSearchSerializer(serializers.Serializer):
    """Request serializer for searching creator affiliate orders."""
    discord_id = serializers.CharField(
        max_length=100,
        required=True,
        help_text="Discord ID of the creator"
    )
    create_time_ge = serializers.IntegerField(
        required=False,
        help_text="Filter orders created on or after this Unix timestamp. If create_time_ge is filled but create_time_lt is empty, create_time_lt will default to the current time."
    )
    create_time_lt = serializers.IntegerField(
        required=False,
        help_text="Filter orders created before this Unix timestamp. If create_time_lt is filled but create_time_ge is empty, create_time_ge will default to the earliest shop time."
    )
    status = serializers.ChoiceField(
        choices=["SETTLED", "PENDING", "CANCELLED"],
        required=False,
        help_text="Filter by order status. Valid values: SETTLED (paid), PENDING (pending), CANCELLED. If not provided, returns all statuses."
    )


class AffiliateOrderPriceSerializer(serializers.Serializer):
    """Serializer for price information in affiliate orders."""
    amount = serializers.CharField(
        max_length=50,
        required=False,
        help_text="Price amount (e.g., 'Rp9.900')"
    )
    currency = serializers.CharField(
        max_length=10,
        required=False,
        help_text="Currency code (e.g., 'IDR')"
    )


class AffiliateOrderSkuSerializer(serializers.Serializer):
    """Serializer for SKU details in affiliate orders."""
    id = serializers.CharField(
        max_length=100,
        required=False,
        help_text="SKU ID"
    )
    campaign_id = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Campaign ID"
    )
    open_collaboration_id = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Open collaboration ID"
    )
    target_collaboration_id = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Target collaboration ID"
    )
    product_name = serializers.CharField(
        max_length=500,
        required=False,
        help_text="Product name"
    )
    product_id = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Product ID"
    )
    price = AffiliateOrderPriceSerializer(
        required=False,
        help_text="Product price"
    )
    shop_name = serializers.CharField(
        max_length=255,
        required=False,
        help_text="Shop name"
    )
    content_type = serializers.CharField(
        max_length=50,
        required=False,
        help_text="Content type (e.g., 'LIVE', 'VIDEO')"
    )
    content_id = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Content ID"
    )
    quantity = serializers.IntegerField(
        required=False,
        help_text="Quantity ordered"
    )
    commission_rate = serializers.IntegerField(
        required=False,
        help_text="Commission rate (in basis points, e.g., 1000 = 10%)"
    )
    commission_tier_setting = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Commission tier setting (e.g., '3.0 OR 5.0')"
    )
    commission_model = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Commission model (e.g., 'Tiered commission')"
    )
    commission_bonus_rate = serializers.IntegerField(
        required=False,
        help_text="Commission bonus rate (in basis points)"
    )
    estimated_commission_base = AffiliateOrderPriceSerializer(
        required=False,
        help_text="Estimated commission base amount"
    )
    shop_ads_commission_rate = serializers.IntegerField(
        required=False,
        help_text="Shop ads commission rate (in basis points)"
    )
    estimated_bonus_commission = AffiliateOrderPriceSerializer(
        required=False,
        help_text="Estimated bonus commission"
    )
    estimated_shop_ads_commission = AffiliateOrderPriceSerializer(
        required=False,
        help_text="Estimated shop ads commission"
    )
    estimated_commission = AffiliateOrderPriceSerializer(
        required=False,
        help_text="Estimated commission"
    )
    actual_commission = AffiliateOrderPriceSerializer(
        required=False,
        help_text="Actual commission"
    )
    actual_bonus_commission = AffiliateOrderPriceSerializer(
        required=False,
        help_text="Actual bonus commission"
    )
    actual_commission_base = AffiliateOrderPriceSerializer(
        required=False,
        help_text="Actual commission base amount"
    )
    actual_shop_ads_commission = AffiliateOrderPriceSerializer(
        required=False,
        help_text="Actual shop ads commission"
    )
    returned_quantity = serializers.IntegerField(
        required=False,
        help_text="Quantity returned"
    )
    refunded_quantity = serializers.IntegerField(
        required=False,
        help_text="Quantity refunded"
    )
    tag = serializers.CharField(
        max_length=255,
        required=False,
        help_text="Order tag"
    )
    creator_commission_reward_rate = serializers.IntegerField(
        required=False,
        help_text="Creator commission reward rate (in basis points)"
    )
    estimated_creator_commission_reward_fee = AffiliateOrderPriceSerializer(
        required=False,
        help_text="Estimated creator commission reward fee"
    )
    actual_creator_commission_reward_fee = AffiliateOrderPriceSerializer(
        required=False,
        help_text="Actual creator commission reward fee"
    )


class AffiliateOrderSerializer(serializers.Serializer):
    """Serializer for individual affiliate order."""
    id = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Order ID"
    )
    create_time = serializers.IntegerField(
        required=False,
        help_text="Order creation time (Unix timestamp)"
    )
    delivery_time = serializers.IntegerField(
        required=False,
        help_text="Order delivery time (Unix timestamp)"
    )
    status = serializers.CharField(
        max_length=50,
        required=False,
        help_text="Order status (e.g., 'SETTLED', 'PENDING')"
    )
    skus = AffiliateOrderSkuSerializer(
        many=True,
        required=False,
        help_text="List of SKUs in the order"
    )


class CreatorAffiliateOrderResponseSerializer(serializers.Serializer):
    """Response serializer for creator affiliate orders."""
    orders = AffiliateOrderSerializer(
        many=True,
        required=False,
        help_text="List of affiliate orders"
    )
    total_count = serializers.IntegerField(
        required=False,
        help_text="Total number of orders"
    )


# =============================================================================
# Open Collaboration Products Serializers
# =============================================================================

class OpenCollaborationProductsSearchSerializer(serializers.Serializer):
    """Request serializer for getting open collaboration products by product IDs."""
    discord_id = serializers.CharField(
        max_length=100,
        required=True,
        help_text="Discord ID of the creator"
    )
    product_ids = serializers.ListField(
        child=serializers.CharField(max_length=50),
        required=True,
        min_length=1,
        help_text="List of product IDs to fetch"
    )
