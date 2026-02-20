from django.urls import path
from .showcase_products import AddShowcaseProductsView, GetShowcaseProductsView, AddShowcaseProductsDirectView
from .creator_info import CreatorInfoView
from .sample_applications import SearchSampleApplicationsView
from .sample_labels import (
    GetSampleLabelView,
    GenerateAffiliateSharingLinkView,
    GetSampleLabelWithDeepLinkView,
)
from .affiliate_orders import SearchCreatorAffiliateOrdersView, GetOpenCollaborationProductsView
from .referrals import GetReferralLinkView, GetMyReferralsView

urlpatterns = [
    path(
        "add-to-showcase/",
        AddShowcaseProductsView.as_view(),
        name="add_product_to_showcase",
    ),
    path(
        "add-to-showcase-direct/",
        AddShowcaseProductsDirectView.as_view(),
        name="add_product_to_showcase_direct",
    ),
    path(
        "get-showcase-products/",
        GetShowcaseProductsView.as_view(),
        name="get_showcase_products",
    ),
    path(
        "info/",
        CreatorInfoView.as_view(),
        name="creator_info",
    ),
    path(
        "sample-applications/search/",
        SearchSampleApplicationsView.as_view(),
        name="search_sample_applications",
    ),
    path(
        "affiliate-orders/search/",
        SearchCreatorAffiliateOrdersView.as_view(),
        name="search_creator_affiliate_orders",
    ),
    path(
        "open-collaboration-products/",
        GetOpenCollaborationProductsView.as_view(),
        name="get_open_collaboration_products",
    ),
    # Sample labels
    path(
        "sample-label/",
        GetSampleLabelView.as_view(),
        name="get_sample_label",
    ),
    path(
        "generate-sharing-link/",
        GenerateAffiliateSharingLinkView.as_view(),
        name="generate_affiliate_sharing_link",
    ),
    path(
        "sample-label-with-link/",
        GetSampleLabelWithDeepLinkView.as_view(),
        name="get_sample_label_with_deep_link",
    ),
    # Referral endpoints
    path(
        "referral-link/",
        GetReferralLinkView.as_view(),
        name="get_referral_link",
    ),
    path(
        "referrals/",
        GetMyReferralsView.as_view(),
        name="get_my_referrals",
    ),
]
