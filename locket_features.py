"""
locket_features.py - Shared Locket Gold VIP feature payloads, Shadowrocket/Surge/Loon
modules, and MITM JS scripts (ported & unified from trongthaohub/locket-gold).
"""

import json
import datetime
import urllib.parse

DEFAULT_WIDGET_FRAME_URL = "https://i.ibb.co/TDzZcsNT/totoro.png"
DEFAULT_WIDGET_FRAME_UID = "custom_33af336e9017a9e1"
DEFAULT_POPUP_IMAGE_URL = "https://i.ibb.co/TDzZcsNT/totoro.png"


def get_full_revenuecat_gold_response(
    app_user_id="anonymous",
    expires_date="9999-01-01T00:00:00Z",
    purchase_date=None,
):
    now_dt = datetime.datetime.now(datetime.timezone.utc)
    now_iso = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    now_ms = int(now_dt.timestamp() * 1000)
    far_future = expires_date or "9999-01-01T00:00:00Z"
    past = purchase_date or now_iso

    def make_entitlement(product_id):
        return {
            "expires_date": far_future,
            "grace_period_expires_date": None,
            "product_identifier": product_id,
            "purchase_date": past,
        }

    def make_subscription(product_id, amount=399000.0, currency="VND"):
        return {
            "auto_resume_date": None,
            "billing_issues_detected_at": None,
            "display_name": product_id,
            "expires_date": far_future,
            "grace_period_expires_date": None,
            "is_sandbox": False,
            "management_url": "https://apps.apple.com/account/subscriptions",
            "original_purchase_date": past,
            "ownership_type": "PURCHASED",
            "period_type": "normal",
            "price": {"amount": amount, "currency": currency},
            "purchase_date": past,
            "refunded_at": None,
            "store": "app_store",
            "store_transaction_id": "2000001108724193",
            "unsubscribe_detected_at": None,
        }

    return {
        "request_date": now_iso,
        "request_date_ms": now_ms,
        "subscriber": {
            "entitlements": {
                "Gold": make_entitlement("locket_1600_1y"),
                "gold": make_entitlement("locket_gold_yearly_2099"),
                "pro": make_entitlement("locket_gold_yearly_2099"),
            },
            "first_seen": past,
            "last_seen": now_iso,
            "management_url": "https://apps.apple.com/account/subscriptions",
            "non_subscriptions": {},
            "original_app_user_id": app_user_id,
            "original_application_version": "1.0",
            "original_purchase_date": past,
            "other_purchases": {},
            "subscriptions": {
                "locket_1600_1y": make_subscription("locket_1600_1y", 399000.0, "VND"),
                "locket_gold_yearly_2099": make_subscription("locket_gold_yearly_2099", 0.0, "VND"),
            },
        },
    }


def get_non_gold_revenuecat_response(app_user_id="anonymous"):
    now_dt = datetime.datetime.now(datetime.timezone.utc)
    now_iso = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    now_ms = int(now_dt.timestamp() * 1000)
    return {
        "request_date": now_iso,
        "request_date_ms": now_ms,
        "subscriber": {
            "entitlements": {},
            "first_seen": "2024-01-01T00:00:00Z",
            "last_seen": now_iso,
            "management_url": None,
            "non_subscriptions": {},
            "original_app_user_id": app_user_id,
            "original_application_version": "1.0",
            "original_purchase_date": "2024-01-01T00:00:00Z",
            "other_purchases": {},
            "subscriptions": {},
        },
    }


def get_full_firebase_remote_config(widget_frame_url=None):
    frame_url = (widget_frame_url or DEFAULT_WIDGET_FRAME_URL).strip() or DEFAULT_WIDGET_FRAME_URL
    now_ms_str = str(int(datetime.datetime.now(datetime.timezone.utc).timestamp() * 1000))
    feature_gates_map = {
        "app_icon_picker": "enabled",
        "appIconPicker": "enabled",
        "camera_roll": "enabled",
        "cameraRoll": "enabled",
        "camera_theme": "enabled",
        "cameraTheme": "enabled",
        "camera_filter_sheet": "enabled",
        "cameraFilterSheet": "enabled",
        "camera_filters": "enabled",
        "cameraFilters": "enabled",
        "custom_filters": "enabled",
        "customFilters": "enabled",
        "allows_custom_filters": "enabled",
        "allowsCustomFilters": "enabled",
        "custom_filter_generation": "enabled",
        "ai_looks": "enabled",
        "aiLooks": "enabled",
        "ai_filters": "enabled",
        "aiFilters": "enabled",
        "ai_generation": "enabled",
        "create_look": "enabled",
        "create_looks": "enabled",
        "generative_filters": "enabled",
        "generative_ai": "enabled",
        "prompt_filters": "enabled",
        "custom_appearance": "enabled",
        "makeover": "enabled",
        "verified_badge": "enabled",
        "locket_views": "enabled",
        "long_captions": "enabled",
        "longer_video": "enabled",
        "longerVideo": "enabled",
        "longer_videos": "enabled",
        "longerVideos": "enabled",
        "video_recording": "enabled",
        "video_upload": "enabled",
        "camera_roll_video": "enabled",
        "unlimited_friends": "enabled",
        "priority_support": "enabled",
        "profile_badge": "enabled",
        "remove_ads": "enabled",
        "video": "enabled",
        "custom_widget_frames": "enabled",
        "streak_recovery": "enabled",
        "streak_reminders": "enabled",
        "holiday_effects": "enabled",
        "holiday_filters": "enabled",
        "holiday_moments": "enabled",
        "view_holiday_moments": "enabled",
        "can_view_holiday_effects": "enabled",
        "seasonal_effects": "enabled",
        "seasonal_frames": "enabled",
        "view_all_history": "enabled",
        "past_moments": "enabled",
        "all_access": "enabled",
        "gold_entitlement": "enabled",
        "camera_filter_holidays": "enabled",
        "effects": "enabled",
        "filter_packs": "enabled",
        "moment_effects": "enabled",
        "calendar_rewind": "enabled",
        "locket_yearbook": "enabled",
        "yearbook": "enabled",
        "streak_freeze": "enabled",
        "unlimited_streak_restores": "enabled",
        "ghost_mode": "enabled",
        "stealth_views": "enabled",
        "incognito_views": "enabled",
        "music_caption_full_preview": "enabled",
        "music_caption_lyrics": "enabled",
        "camera_hdr": "enabled",
        "camera_stabilization": "enabled",
        "fps_60": "enabled",
        "camera_timer": "enabled",
        "cameraTimer": "enabled",
        "self_timer": "enabled",
        "selfTimer": "enabled",
        "timer": "enabled",
        "countdown_timer": "enabled",
        "countdown": "enabled",
        "celebrity_inbox": "enabled",
        "conversation_drafts": "enabled",
    }

    overlay_items_list = [
        {
            "section": "🎨 General",
            "items": [
                {"overlay_id": "caption:standard", "source": "local", "caption": {"type": "standard"}},
                {"overlay_id": "caption:review", "source": "local", "caption": {"type": "review"}},
                {"overlay_id": "caption:music", "source": "local", "caption": {"type": "music"}},
                {"overlay_id": "caption:location", "source": "local", "caption": {"type": "location"}},
                {"overlay_id": "caption:weather", "source": "local", "caption": {"type": "weather"}},
                {"overlay_id": "caption:time", "source": "local", "caption": {"type": "time"}},
                {"overlay_id": "caption:streak", "source": "local", "caption": {"type": "streak"}},
                {"overlay_id": "caption:star_sign", "source": "local", "caption": {"type": "star_sign"}},
                {"overlay_id": "caption:poll", "source": "local", "caption": {"type": "poll"}},
                {"overlay_id": "caption:color_palette", "source": "local", "caption": {"type": "color_palette"}},
                {"overlay_id": "caption:locket_count", "source": "local", "caption": {"type": "locket_count"}},
            ],
        },
        {
            "section": "🎨 Holiday Caption",
            "items": [
                {"overlay_id": "caption:halloween_2026", "source": "remote", "caption": {"background": {"colors": ["#150804", "#C8540D"]}, "icon": {"data": "🎃", "type": "emoji"}, "max_lines": 1, "text": "Halloween", "text_color": "#FFB182", "type": "static_content"}},
                {"overlay_id": "caption:autumn_2026", "source": "remote", "caption": {"background": {"colors": ["#FFE0A0", "#F6A53A"]}, "icon": {"data": "🍂", "type": "emoji"}, "max_lines": 1, "text": "Xin chào Mùa Thu", "text_color": "#FFFFFF", "type": "static_content"}},
                {"overlay_id": "caption:christmas_day_2026", "source": "remote", "caption": {"background": {"colors": ["#E53935", "#A81818"]}, "icon": {"data": "🎄", "type": "emoji"}, "max_lines": 1, "text": "Giáng sinh an lành", "text_color": "#FFFFFF", "type": "static_content"}},
                {"overlay_id": "caption:new_years_day_2027", "source": "remote", "caption": {"background": {"colors": ["#3B00EC", "#823FFF"]}, "icon": {"data": "💫", "type": "emoji"}, "max_lines": 1, "text": "Xin chào 2027!", "text_color": "#FFFFFF", "type": "static_content"}},
            ],
        },
        {
            "section": "🎨 Decorative by Locket",
            "items": [
                {"overlay_id": "caption:party_time", "source": "remote", "caption": {"background": {"colors": ["#5EFFF5", "#FCFF57"]}, "icon": {"data": "🪩", "type": "emoji"}, "max_lines": 1, "text": "Party Time!", "text_color": "#000000E6", "type": "static_content"}},
                {"overlay_id": "caption:good_morning", "source": "remote", "caption": {"background": {"colors": ["#EF7402", "#EABF0F"]}, "icon": {"data": "☀️", "type": "emoji"}, "max_lines": 1, "text": "Good morning", "text_color": "#FFFFFFE5", "type": "static_content"}},
                {"overlay_id": "caption:goodnight", "source": "remote", "caption": {"background": {"colors": ["#370C6F", "#575CD4"]}, "icon": {"data": "🌙", "type": "emoji"}, "max_lines": 1, "text": "Goodnight", "text_color": "#FFFFFFE6", "type": "static_content"}},
                {"overlay_id": "caption:ootd", "source": "remote", "caption": {"background": {"colors": ["#FFFFFF", "#DBDBDB"]}, "icon": {"data": "🕶", "type": "emoji"}, "max_lines": 1, "text": "OOTD", "text_color": "#101010E6", "type": "static_content"}},
                {"overlay_id": "caption:miss_you", "source": "remote", "caption": {"background": {"colors": ["#EC0C00", "#FF493F"]}, "icon": {"data": "🥰", "type": "emoji"}, "max_lines": 1, "text": "Miss you", "text_color": "#FFFFFFDB", "type": "static_content"}},
            ],
        },
        {
            "section": "🎨 Trend TikTok & Gen Z",
            "items": [
                {"overlay_id": "caption:chay_ngay_di", "source": "remote", "caption": {"background": {"colors": ["#D31027", "#EA384D"]}, "icon": {"data": "🏃", "type": "emoji"}, "max_lines": 1, "text": "Chạy ngay đi", "text_color": "#FFFFFFE6", "type": "static_content"}},
                {"overlay_id": "caption:oach_xa_lach", "source": "remote", "caption": {"background": {"colors": ["#11998E", "#38EF7D"]}, "icon": {"data": "🥬", "type": "emoji"}, "max_lines": 1, "text": "Oách xà lách", "text_color": "#FFFFFF", "type": "static_content"}},
                {"overlay_id": "caption:ua_alo", "source": "remote", "caption": {"background": {"colors": ["#8E2DE2", "#4A00E0"]}, "icon": {"data": "📞", "type": "emoji"}, "max_lines": 1, "text": "Ủa alo?", "text_color": "#FFFFFF", "type": "static_content"}},
                {"overlay_id": "caption:tuyet_doi_dien_anh", "source": "remote", "caption": {"background": {"colors": ["#455A64", "#263238"]}, "icon": {"data": "🎬", "type": "emoji"}, "max_lines": 1, "text": "Tuyệt đối điện ảnh", "text_color": "#FFFFFFE6", "type": "static_content"}},
                {"overlay_id": "caption:overthinking_vai_chuong", "source": "remote", "caption": {"background": {"colors": ["#2C3E50", "#4CA1AF"]}, "icon": {"data": "🤯", "type": "emoji"}, "max_lines": 1, "text": "Overthinking", "text_color": "#FFFFFFE6", "type": "static_content"}},
                {"overlay_id": "caption:check_var", "source": "remote", "caption": {"background": {"colors": ["#11998E", "#38EF7D"]}, "icon": {"data": "📺", "type": "emoji"}, "max_lines": 1, "text": "Check VAR liền", "text_color": "#FFFFFFE6", "type": "static_content"}},
                {"overlay_id": "caption:ngoan_xinh_yeu", "source": "remote", "caption": {"background": {"colors": ["#FFAFBD", "#FFC3A0"]}, "icon": {"data": "🌸", "type": "emoji"}, "max_lines": 1, "text": "Ngoan xinh yêu", "text_color": "#000000E6", "type": "static_content"}},
                {"overlay_id": "caption:doi_roi", "source": "remote", "caption": {"background": {"colors": ["#FF5F6D", "#FFC371"]}, "icon": {"data": "😤", "type": "emoji"}, "max_lines": 1, "text": "Dỗi rồi", "text_color": "#FFFFFF", "type": "static_content"}},
                {"overlay_id": "caption:deadline_ruot", "source": "remote", "caption": {"background": {"colors": ["#ED213A", "#93291E"]}, "icon": {"data": "🔥", "type": "emoji"}, "max_lines": 1, "text": "Deadline dí", "text_color": "#FFFFFFE6", "type": "static_content"}},
            ],
        },
        {
            "section": "📍 Check-in & Thời Tiết",
            "items": [
                {"overlay_id": "caption:checkin_dalat", "source": "remote", "caption": {"background": {"colors": ["#134E5E", "#71B280"]}, "icon": {"data": "🌲", "type": "emoji"}, "max_lines": 1, "text": "Đà Lạt Mộng Mơ", "text_color": "#FFFFFFE6", "type": "static_content"}},
                {"overlay_id": "caption:checkin_hanoi", "source": "remote", "caption": {"background": {"colors": ["#C33764", "#1D2671"]}, "icon": {"data": "🏮", "type": "emoji"}, "max_lines": 1, "text": "Hà Nội 36 Phố Phường", "text_color": "#FFFFFFE6", "type": "static_content"}},
                {"overlay_id": "caption:checkin_saigon", "source": "remote", "caption": {"background": {"colors": ["#FF416C", "#FF4B2B"]}, "icon": {"data": "🏙️", "type": "emoji"}, "max_lines": 1, "text": "Sài Gòn Hoa Lệ", "text_color": "#FFFFFFE6", "type": "static_content"}},
                {"overlay_id": "caption:weather_rain", "source": "remote", "caption": {"background": {"colors": ["#3a7bd5", "#3a6073"]}, "icon": {"data": "🌧️", "type": "emoji"}, "max_lines": 1, "text": "Mưa rào lãng mạn", "text_color": "#FFFFFFE6", "type": "static_content"}},
            ],
        },
    ]

    entries = {
        # Cache control & Legacy / Core Gold flags
        "cache_ttl_seconds": "0",
        "client_cache_ttl_sec": "0",
        "is_gold_enabled": "true",
        "gold_video_length_seconds": "60",
        "max_video_size_mb": "100",
        "gold_themes_enabled": "true",
        "gold_captions_enabled": "true",
        "can_change_app_icon": "true",
        "android_subscribe_gold_button_enabled": "false",
        "profile_badge_visible": "true",
        "lunar_new_year_app_icon_enabled": "true",
        "longerVideosEnabled": "true",
        "livePhotoCaptureEnabled": "true",
        "star_sign_caption_image_url": "https://storage.googleapis.com/locket-public/overlays/star_signs",

        # 1. Feature Gates & Paywall Bypass
        "feature_gates": json.dumps(feature_gates_map),
        "feature_gates_override": json.dumps(feature_gates_map),
        "upsell_features": json.dumps({
            "app_icon_picker": True,
            "camera_roll": True,
            "camera_theme": True,
            "locket_views": True,
            "remove_ads": True,
            "custom_widget_frames": True,
            "holiday_effects": False,
            "holiday_filters": False,
            "filters": False,
            "camera_filters": False,
        }),
        "paywall_presentation_config": json.dumps({
            "uid": "paywall_testflight",
            "onboarding": False,
            "after_sent_moment": False,
            "on_foreground": False,
            "interval": 2592000,
            "profile_banner": False,
        }),
        "history_gold_upsell_slot_config": json.dumps({
            "appearance_probability": 0,
            "uid": "disabled",
            "show_first_probability": 0,
            "first_slot_position": 999999,
            "interval": 999999,
        }),

        # 2. Camera, 60s Video, Camera Roll Upload & AI Filters
        "camera": json.dumps({
            "gold_max_duration": 60.0,
            "max_duration": 60.0,
            "video_max_duration": 60.0,
            "video_duration": 60.0,
            "ultra_wide": True,
            "volume_button": True,
            "flash_button": True,
            "telephoto": True,
            "srgb": True,
            "hdr": True,
            "hdr_video": True,
            "stabilization": True,
            "fps_60": True,
            "filters": True,
            "effects": True,
            "microphone": True,
            "microphone_enabled": True,
            "sound_enabled": True,
            "timer": True,
            "self_timer": True,
            "countdown": True,
            "countdown_timer": True,
            "timer_durations": [3, 5, 10],
            "quality_mbps": 0.6,
        }),
        "camera_roll": json.dumps({
            "gold_max_duration": 60.0,
            "video_max_duration": 60.0,
            "max_duration": 60.0,
            "trim_max_duration": 60.0,
            "camera_roll_max_duration": 60.0,
            "camera_roll_video_max_duration": 60.0,
            "maximum_duration": 60.0,
            "max_file_size": 104857600,
            "max_upload_bytes": 104857600,
            "quality_mbps": 0.6,
            "flash_button": True,
        }),
        "video_config": json.dumps({
            "enabled": True,
            "max_duration": 60.0,
            "recording_duration": 60.0,
            "longer_videos_duration": 60.0,
            "camera_roll_enabled": True,
            "max_length": 60.0,
        }),
        "camera_filter_config": json.dumps({
            "allows_custom_filters": True,
            "show_filter_button": True,
            "sheet_enabled": True,
            "custom_filters_enabled": True,
            "custom_filters_unlocked": True,
            "custom_filter_generation_enabled": True,
            "allows_custom_prompts": True,
            "unlimited_custom_filters": True,
            "max_custom_filters": 9999,
            "custom_filter_quota": 9999,
            "ai_looks_enabled": True,
            "ai_filters_enabled": True,
            "generative_filters_enabled": True,
            "is_gold_required": False,
            "gold_required": False,
            "requires_gold": False,
            "is_free": True,
            "sheet_filters": [
                {"title": {"en": "Beauty & Tone", "vi": "Beauty & Tone Màu"}, "filter_ids": ["iphone_beauty_1", "iphone_beauty_2", "korean_glow", "milky_white", "film_vintage"]},
                {"title": {"en": "Seasons", "vi": "Mô Phỏng Mùa"}, "filter_ids": ["spring_peach", "spring_sun", "summer_ocean", "summer_sunset", "autumn_leaves"]},
                {"title": {"en": "AI Styles", "vi": "Phong Cách AI"}, "filter_ids": ["ai_anime", "cyberpunk_neon", "bw_noir"]},
                {"title": {"en": "Photobooth", "vi": "Photobooth & Khung"}, "filter_ids": ["pb_khung2_polaroid", "pb_khung4_classic", "pb_khung4_pink", "pb_khung4_dark", "frame_gold_vip"]},
                {"title": {"en": "Goofy"}, "filter_ids": ["okay_wig", "influencer", "looks_maxxing", "toothless", "bye_brows"]},
                {"title": {"en": "Looks"}, "filter_ids": ["bowling_ball", "blonde_bleached", "beard", "bob_cut", "buns", "tatted", "mohawk", "braces"]},
                {"title": {"en": "Celebrate"}, "filter_ids": ["slimed", "princess", "disco_lights", "cash_money", "happy_birthday"]},
                {"title": {"en": "Cute"}, "filter_ids": ["cutesy", "sticker_face", "flower_crown", "love_bug"]},
                {"title": {"en": "Holidays"}, "filter_ids": ["sweet_hearts", "elf_cutout", "santa_cutout", "frosty"]},
            ],
            "picker_filters": [
                "iphone_beauty_1", "iphone_beauty_2", "korean_glow", "milky_white", "film_vintage",
                "spring_peach", "spring_sun", "summer_ocean", "summer_sunset", "autumn_leaves",
                "ai_anime", "cyberpunk_neon", "bw_noir",
                "pb_khung2_polaroid", "pb_khung4_classic", "pb_khung4_pink", "pb_khung4_dark", "frame_gold_vip",
                "okay_wig", "influencer", "looks_maxxing", "toothless", "bye_brows",
                "bowling_ball", "blonde_bleached", "beard", "bob_cut", "buns",
                "tatted", "mohawk", "braces", "slimed", "princess",
                "disco_lights", "cash_money", "happy_birthday", "cutesy", "sticker_face",
                "flower_crown", "love_bug", "sweet_hearts", "elf_cutout", "santa_cutout", "frosty",
            ],
        }),
        "camera_roll_preview_enabled": "true",
        "camera_roll_video_enabled": "true",
        "camera_roll_video_upload_enabled": "true",
        "internal_camera_roll_video_upload_enabled": "true",
        "longer_camera_roll_videos_enabled": "true",
        "camera_roll_video_max_duration": "60.0",
        "camera_roll_max_duration": "60.0",
        "max_video_duration": "60.0",
        "video_max_duration": "60.0",
        "video_trim_max_duration": "60.0",
        "trim_max_duration": "60.0",
        "gold_max_duration": "60.0",
        "longer_video_duration": "60.0",
        "longer_videos_duration": "60.0",
        "video_duration": "60.0",
        "video_record_max_duration": "60.0",
        "recording_max_duration": "60.0",
        "maximum_duration": "60.0",
        "max_file_size": "104857600",
        "max_upload_bytes": "104857600",
        "camera_filters_enabled": "true",
        "camera_filter_sheet_enabled": "true",
        "allows_custom_filters": "true",
        "show_filter_button": "true",
        "custom_filters_enabled": "true",
        "custom_filters_unlocked": "true",
        "unlimited_custom_filters": "true",
        "ai_filters_enabled": "true",
        "ai_looks_enabled": "true",
        "holiday_effects_enabled": "true",
        "holiday_filters_enabled": "true",
        "holiday_moments_enabled": "true",
        "video_sound_enabled": "true",
        "microphone_enabled": "true",
        "camera_hdr_enabled": "true",
        "camera_stabilization_enabled": "true",
        "high_quality_video_playback": "true",
        "camera_timer_enabled": "true",
        "self_timer_enabled": "true",
        "countdown_timer_enabled": "true",

        # 3. Ad-Block & Sentry Telemetry Disable
        "history_ads_mode": "off",
        "history_ads_prefetch_count": "0",
        "history_ads_prefetch_immediate": "false",
        "history_ads_prefetch_reroute": "false",
        "history_ads_dynamic_insertion": "false",
        "history_ads_refresh_prefetch_on_foreground": "false",
        "history_ads_floor_price": "0",
        "history_ads_floor_price_att": "0",
        "history_ad_log_displayed_on_background": "false",
        "history_ads_debug_menu": "false",
        "sentry_sample_rate": "0",
        "sentry_network_tracing": "false",
        "sentry_performance_tracking": "false",
        "sentry_trace_sample_rate": "0",
        "sentry_profiles_sample_rate": "0",
        "nimbus_cancellable_requests": "true",
        "history_ads_nimbus_interceptors": json.dumps([]),
        "history_ads_nimbus_formats": json.dumps([]),

        # 4. Unlimited Friends & Celebrity Inbox
        "max_friends_count": "999999999",
        "friend_limit_mode": "0",
        "soft_friend_limit_threshold_count": "999999999",
        "show_friend_limit_on_cam": "false",
        "signup_max_friends_count": "999999999",
        "celebrity_inbox_limit": "999999999",
        "celebrity_inbox_enabled": "true",
        "celebrity_vip_qr_redemption_enabled": "true",
        "hide_friends_enabled": "true",
        "show_all_contacts": "true",
        "custom_profile_pics": "true",
        "profile_menu_v2_enabled": "true",

        # 5. Moments, Views, Reactions, Chat, Groups & Rollcall
        "moment_views_enabled": "true",
        "moment_views_v2": "true",
        "record_moment_views": "true",
        "notify_moment_views": "true",
        "get_moment_views_as_cloud_function": "true",
        "moment_reactions_v2": "true",
        "chat_reactions_enabled": "true",
        "conversation_reactions": "true",
        "typing_indicators_enabled": "true",
        "unsend_message_enabled": "true",
        "reply_prototype_enabled": "true",
        "messages_integration": "true",
        "conversations_enabled": "true",
        "fetch_moments_in_conversation": "true",
        "hide_chat_button": "false",
        "groups_enabled": "true",
        "group_contact_invites_enabled": "true",
        "groups_onboarding_accept_invite_preview_enabled": "true",
        "group_scrapbook_config": json.dumps({
            "enabled": True,
            "moment_limit": 999999999,
            "default_layout": {
                "show_member_joined": True,
                "parallax_percentage": 50,
                "is_device_tilt_enabled": False,
                "cutout_percentage": 100,
            },
            "photos_button_enabled": True,
        }),
        "chat_hyperlink_enabled_mode": "always_enabled",
        "send_to_self_only_mode": "always_enabled",
        "time_travel_rewind_v2_enabled": "true",
        "conversation_drafts_enabled": "1",
        "calendar_delete_moment_enabled": "true",
        "rollcall_enabled": "true",
        "rollcall_comment_actions": "true",
        "rollcall_profile_button": "true",
        "rollcall_prompt_export_after_share": "true",
        "anonymous_views_enabled": "true",
        "stealth_views": "true",
        "bypass_screenshot_detection": "true",

        # 6. Custom Widget Frame & Live Activities
        "widget_frame_event_max_images": "10",
        "android_widget_frame_event_enabled": "true",
        "widget_badge_enabled": "true",
        "widget_badge_v2": "true",
        "widget_stale_state_enabled": "false",
        "widget_last_sent_indicator": "false",
        "custom_widget_frames": "enabled",
        "custom_widget_frames_enabled": "true",
        "widget_frame_event": json.dumps({
            "uid": DEFAULT_WIDGET_FRAME_UID,
            "url": frame_url,
            "use_local_time_zone": True,
            "placement": "below",
            "start_at": "2020-01-01T00:00:00",
            "end_at": "2099-12-31T23:59:59",
            "custom_widget_frames": [],
        }),
        "live_activity_onboarding": "true",
        "live_activity_onboarding_variant": "setup_ready_on_background",
        "register_live_activity_push_to_start_token": "true",
        "notification_preferences_live_activities": "true",
        "activity_bar_enabled": "true",
        "journal_activity_bar_enabled": "true",
        "qr_code_config": json.dumps({"profile_enabled": True, "scanning_enabled": True}),
        "birthday_feature_config": json.dumps({"profile_menu": True, "prompt_interval": 1209600, "show_frame": True}),
        "calendar_friend_birthdays": json.dumps({
            "fetching": True,
            "calendar_display": True,
            "feature_popup": True,
            "settings_visibility_toggle_enabled": True,
            "fetch_ttl_seconds": 86400,
        }),

        # 7. Overlays & Custom Captions (overlay_items restores all captions in app)
        "overlay_navigator_enabled": "true",
        "overlays_v2_config": json.dumps({"suggestions_enabled": True, "enabled": True}),
        "captions_enabled": "true",
        "music_caption_enabled": "true",
        "music_caption_song_preview_enabled": "true",
        "link_caption_link_enabled": "true",
        "overlay_dynamic_captions": json.dumps([
            "standard", "quote", "breaking_news", "poll", "color_palette", "review",
            "music", "location", "weather", "time", "streak", "star_sign",
            "party_time", "locket_count", "good_morning", "goodnight", "ootd",
            "miss_you", "custom", "photo_dump", "battery", "steps", "now_playing",
            "mood", "question", "shoutout", "gold", "vip", "halloween_2026"
        ]),
        "overlay_items": json.dumps(overlay_items_list, ensure_ascii=False),
    }
    return {
        "entries": entries,
        "state": "UPDATE",
        "templateVersion": now_ms_str,
    }


def get_change_profile_response():
    payload = {
        "badge": "locket_gold",
        "badge_tier": "gold",
        "is_gold": True,
        "has_gold": True,
        "success": True,
    }
    return {"data": payload, "result": payload}


def generate_shadowrocket_module(base_url, widget_frame_url=None, all_friends=False):
    base = base_url.rstrip("/")
    frame_q = urllib.parse.quote(widget_frame_url or DEFAULT_WIDGET_FRAME_URL, safe="")
    arg_str = "all_friends=true" if all_friends else "all_friends=false"
    return f"""#!name=Locket Gold VIP Full Tính Năng
#!desc=Mở khóa Locket Gold 2099, Chặn quảng cáo & Sentry, Moment Views, Không giới hạn bạn bè, Khung Widget & Huy hiệu Gold cộng đồng
#!author=Locket Gold VIP
#!system=ios

[Rule]
AND,((DOMAIN,api.locketcamera.com),(PROTOCOL,UDP),(DEST-PORT,443)),REJECT
AND,((DOMAIN,us-central1-locket-4252a.cloudfunctions.net),(PROTOCOL,UDP),(DEST-PORT,443)),REJECT
AND,((DOMAIN,firebaseremoteconfig.googleapis.com),(PROTOCOL,UDP),(DEST-PORT,443)),REJECT

[Script]
# 1. RevenueCat Gold 2099
locket_revenuecat = type=http-response, pattern=^https://api\\.revenuecat\\.com/.+/(receipts|subscribers), script-path={base}/js/locket_revenuecat.js, requires-body=true, max-size=-1, timeout=60

# 2. Xóa header cache (chống lỗi 304)
locket_delete_header = type=http-request, pattern=^https://(api\\.revenuecat\\.com|firebaseremoteconfig\\.googleapis\\.com|api\\.locketcamera\\.com)/.+, script-path={base}/js/locket_delete_header.js, timeout=60

# 3. Firebase Remote Config Full VIP (Ad-block, Moment Views, Widget Frame, Streak, Unlimited Friends)
locket_remote_config = type=http-response, pattern=^https://firebaseremoteconfig\\.googleapis\\.com/.+, script-path={base}/js/locket_remote_config.js?widget_frame={frame_q}, requires-body=true, max-size=-1, timeout=60

# 4. Profile & Huy hiệu Gold cộng đồng + Unblur
locket_vip_profile = type=http-response, pattern=^https://(api\\.locketcamera\\.com|us-central1-locket-4252a\\.cloudfunctions\\.net)/.*, script-path={base}/js/locket_vip_profile.js, argument={arg_str}, requires-body=true, max-size=-1, timeout=60

# 5. Photobooth 2/4 ảnh, AI Filter & Caption (Self-Hosted)
locket_filters = type=http-request, pattern=^https://(api\\.locketcamera\\.com|us-central1-locket-4252a\\.cloudfunctions\\.net)/(?:[^?#]*/)?generateFilteredImage(?:\\?.*)?$, script-path={base}/js/locket_filters.js, requires-body=true, max-size=-1, timeout=120
locket_captions = type=http-request, pattern=^https://(api\\.locketcamera\\.com|us-central1-locket-4252a\\.cloudfunctions\\.net)/(?:[^?#]*/)?generateCaption(?:\\?.*)?$, script-path={base}/js/locket_filters.js, requires-body=true, max-size=-1, timeout=35

[MITM]
hostname = %APPEND% api.locketcamera.com, us-central1-locket-4252a.cloudfunctions.net, firebaseremoteconfig.googleapis.com, api.revenuecat.com
"""


def generate_surge_sgmodule(base_url, widget_frame_url=None, all_friends=False):
    return generate_shadowrocket_module(base_url, widget_frame_url, all_friends)


def generate_js_script(script_name, base_url, widget_frame_url=None, all_friends=False, vip_users=None):
    base = base_url.rstrip("/")
    frame_url = (widget_frame_url or DEFAULT_WIDGET_FRAME_URL).strip() or DEFAULT_WIDGET_FRAME_URL
    vip_list_json = json.dumps(list(vip_users or []))

    if script_name == "locket_revenuecat.js":
        rc_json = json.dumps(get_full_revenuecat_gold_response("locket_vip"))
        return f"""// Locket Gold RevenueCat Unlock (2099)
var body = $response.body;
try {{
    var obj = JSON.parse(body || "{{}}");
    var patch = {rc_json};
    obj.subscriber = obj.subscriber || {{}};
    obj.subscriber.subscriptions = Object.assign(obj.subscriber.subscriptions || {{}}, patch.subscriber.subscriptions);
    obj.subscriber.entitlements = Object.assign(obj.subscriber.entitlements || {{}}, patch.subscriber.entitlements);
    $done({{ body: JSON.stringify(obj) }});
}} catch (e) {{
    $done({{ body: JSON.stringify({rc_json}) }});
}}
"""

    if script_name == "locket_delete_header.js":
        return """// Remove cache headers to prevent 304 Not Modified
var headers = Object.assign({}, ($request && $request.headers) || {});
for (var k in headers) {
    if (Object.prototype.hasOwnProperty.call(headers, k)) {
        var lk = k.toLowerCase();
        if (lk === "if-none-match" || lk === "if-modified-since" || lk === "x-revenuecat-etag") {
            delete headers[k];
        }
    }
}
$done({ headers: headers });
"""

    if script_name == "locket_remote_config.js":
        rc_entries = json.dumps(get_full_firebase_remote_config(frame_url)["entries"])
        return f"""// Locket Firebase Remote Config Full VIP
var DEFAULT_FRAME = {json.dumps(frame_url)};
var obj = {{}};
try {{ obj = JSON.parse($response.body || "{{}}"); }} catch (e) {{ obj = {{}}; }}
obj.entries = Object.assign(obj.entries || {{}}, {rc_entries});
try {{
    var wf = JSON.parse(obj.entries.widget_frame_event || "{{}}");
    wf.url = DEFAULT_FRAME;
    obj.entries.widget_frame_event = JSON.stringify(wf);
}} catch (e) {{}}
$done({{ body: JSON.stringify(obj) }});
"""

    if script_name == "locket_vip_profile.js":
        return f"""// Locket Gold Profile Badge, Community VIP Sync & Unblur
const WORKER_HOST = {json.dumps(base)};
const VIP_STORE_KEY = "LOCKET_VIP_COMMUNITY";
const SELF_UID_KEY = "LOCKET_SELF_UID";
const BASE_VIP_USERS = {vip_list_json};

function applyGoldBadge(target) {{
    if (!target || typeof target !== "object") return;
    target.badge = "locket_gold";
    target.badge_tier = "gold";
    target.show_badge = true;
    target.is_gold = true;
    target.has_gold = true;
    target.gold = true;
    target.gold_subscription = true;
    target.has_gold_subscription = true;
    target.tier = "gold";
    target.subscription_status = "active";
    if (target.user && typeof target.user === "object" && target.user !== target) applyGoldBadge(target.user);
    if (target.friend && typeof target.friend === "object" && target.friend !== target) applyGoldBadge(target.friend);
}}

function isNodeVip(target, vSet) {{
    if (!target || typeof target !== "object") return false;
    var uid = String(target.uid || target.user_id || target.id || target.friend_uid || "").toLowerCase().trim();
    if (uid && vSet.has(uid)) return true;
    var uname = String(target.username || target.friend_username || "").toLowerCase().trim();
    if (uname && vSet.has(uname)) return true;
    if (target.user && isNodeVip(target.user, vSet)) return true;
    if (target.friend && isNodeVip(target.friend, vSet)) return true;
    return false;
}}

var reqUrl = (typeof $request !== "undefined" && $request.url) ? $request.url : "";
var body = ($response && $response.body) ? $response.body : "";
var status = ($response && ($response.status || $response.statusCode)) || 200;
var customArg = (typeof $argument === "string" && $argument.trim()) ? $argument.trim().toLowerCase() : "";
var unlockAllFriends = customArg.includes("all_friends=true");

var vipSet = new Set(BASE_VIP_USERS.map(function(u) {{ return String(u).toLowerCase().trim(); }}));
var myUid = (typeof $persistentStore !== "undefined") ? $persistentStore.read(SELF_UID_KEY) : null;
if (myUid) vipSet.add(String(myUid).toLowerCase().trim());

if (typeof $persistentStore !== "undefined") {{
    try {{
        var raw = $persistentStore.read(VIP_STORE_KEY);
        if (raw) {{
            var arr = JSON.parse(raw);
            if (Array.isArray(arr)) arr.forEach(function(id) {{ if (id) vipSet.add(String(id).toLowerCase().trim()); }});
        }}
    }} catch (e) {{}}
}}

if (body && typeof body === "string") {{
    try {{
        var obj = JSON.parse(body);
        var isFriendsOrFeed = /getFriends|getUsers|fetchFriends|getRecipients|recipients|moments|fetchMoments|getMoments|contacts/i.test(reqUrl);
        if (!isFriendsOrFeed && (status === 402 || status === 403)) status = 200;

        function walk(node) {{
            if (!node || typeof node !== "object") return;
            if (Array.isArray(node)) {{
                for (var i = 0; i < node.length; i++) walk(node[i]);
                return;
            }}
            var isSelf = Boolean((myUid && String(node.uid || node.id || "").toLowerCase() === String(myUid).toLowerCase()) || ("email" in node && node.email) || ("push_token" in node && node.push_token));
            if (isSelf) {{
                applyGoldBadge(node);
                node.can_use_filters = true;
                node.can_use_gold_features = true;
                node.has_ai_access = true;
                var uid = String(node.uid || node.id || "").trim();
                var uname = String(node.username || "").trim();
                if (uid && typeof $persistentStore !== "undefined") $persistentStore.write(uid, SELF_UID_KEY);
                if ((uid || uname) && typeof $httpClient !== "undefined") {{
                    $httpClient.get(WORKER_HOST + "/api/register-vip?uid=" + encodeURIComponent(uid) + "&username=" + encodeURIComponent(uname), function() {{}});
                }}
            }} else if (unlockAllFriends || isNodeVip(node, vipSet)) {{
                applyGoldBadge(node);
            }}
            ["is_locked", "locked", "requires_gold", "require_gold", "gold_only", "paywall", "show_paywall", "blurred", "is_blurred", "needs_gold"].forEach(function(f) {{
                if (f in node) node[f] = false;
            }});
            ["can_view", "unlocked", "is_unlocked", "can_use_filter", "allowed", "can_use_filters"].forEach(function(t) {{
                if (t in node) node[t] = true;
            }});
            Object.keys(node).forEach(function(k) {{
                if (k !== "badge" && k !== "is_gold" && k !== "has_gold" && k !== "tier" && k !== "gold") {{
                    walk(node[k]);
                }}
            }});
        }}
        walk(obj);
        body = JSON.stringify(obj);
    }} catch (e) {{}}
}}

if (typeof $httpClient !== "undefined") {{
    try {{
        $httpClient.get(WORKER_HOST + "/api/vip-users", function(err, resp, data) {{
            if (!err && data) {{
                try {{
                    var r = JSON.parse(data);
                    if (r && Array.isArray(r.identifiers) && typeof $persistentStore !== "undefined") {{
                        $persistentStore.write(JSON.stringify(r.identifiers), VIP_STORE_KEY);
                    }}
                }} catch (e) {{}}
            }}
        }});
    }} catch (e) {{}}
}}

$done({{ status: status, body: body }});
"""

    if script_name == "locket_filters.js":
        parsed_host = urllib.parse.urlparse(base).hostname or "localhost"
        return f"""// Self-Hosted Locket Filters, Photobooth & Caption Bridge
var WORKER = {json.dumps(base + "/generateFilteredImage")};
var CAPTION_WORKER = {json.dumps(base + "/generateCaption")};
var ALLOWED_HOST = {json.dumps(parsed_host)};
var NATIVE_API = /^https:\\/\\/(?:api\\.locketcamera\\.com|us-central1-locket-4252a\\.cloudfunctions\\.net)\\/(?:[^?#]*\\/)?generateFilteredImage(?:\\?|$)/i;
var NATIVE_CAPTION_API = /^https:\\/\\/(?:api\\.locketcamera\\.com|us-central1-locket-4252a\\.cloudfunctions\\.net)\\/(?:[^?#]*\\/)?generateCaption(?:\\?|$)/i;
var isCaptionRequest = false;
var finished = false;

function done(value) {{
    if (finished) return;
    finished = true;
    $done(value);
}}
function respondError(code, message) {{
    done({{ response: {{
        status: code,
        headers: {{ "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" }},
        body: JSON.stringify({{ error: {{ status: isCaptionRequest ? "CAPTION_BACKEND_ERROR" : "FILTER_BACKEND_ERROR", message: message }} }})
    }}}});
}}
function getHeader(source, name) {{
    for (var key in source) {{
        if (Object.prototype.hasOwnProperty.call(source, key) && key.toLowerCase() === name.toLowerCase()) return source[key];
    }}
    return "";
}}

(function run() {{
    isCaptionRequest = NATIVE_CAPTION_API.test($request.url || "");
    if (!isCaptionRequest && !NATIVE_API.test($request.url || "")) return done({{}});
    if (($request.method || "POST").toUpperCase() !== "POST") return done({{}});

    var original;
    try {{
        original = JSON.parse($request.body || "{{}}");
        if (!original || !original.data || typeof original.data !== "object") throw Error("INVALID_DATA");
        if (!isCaptionRequest && (typeof original.data.image_url !== "string" || !original.data.image_url)) throw Error("IMAGE_URL_MISSING");
    }} catch (e) {{
        return respondError(400, "INVALID_NATIVE_REQUEST");
    }}

    if (!isCaptionRequest && !original.data.captured_at) original.data.captured_at = new Date().toISOString();
    var nativeHeaders = $request.headers || {{}};
    var workerHeaders = {{ "Content-Type": "application/json", "Accept": "application/json" }};
    var auth = getHeader(nativeHeaders, "authorization");
    var appCheck = getHeader(nativeHeaders, "x-firebase-appcheck");
    if (auth) workerHeaders.Authorization = auth;
    if (appCheck) workerHeaders["X-Firebase-AppCheck"] = appCheck;

    if (typeof $httpClient === "undefined" || typeof $httpClient.post !== "function") {{
        return respondError(503, "HTTPCLIENT_UNAVAILABLE");
    }}
    $httpClient.post({{
        url: isCaptionRequest ? CAPTION_WORKER : WORKER,
        headers: workerHeaders,
        body: JSON.stringify(original),
        timeout: isCaptionRequest ? 25 : 95
    }}, function (error, response, responseBody) {{
        if (error || !response) return respondError(502, "WORKER_CONNECTION_FAILED");
        var status = Number(response.status || response.statusCode || 0);
        var result;
        try {{ result = JSON.parse(String(responseBody || "")); }}
        catch (e) {{ return respondError(502, "WORKER_INVALID_JSON"); }}

        if (status !== 200) {{
            return respondError(status >= 400 && status < 600 ? status : 502,
                String(result.error && result.error.message || "WORKER_HTTP_" + status));
        }}

        if (isCaptionRequest) {{
            if (!result.result || typeof result.result.caption !== "string") return respondError(502, "WORKER_CAPTION_MISSING");
            return done({{ response: {{
                status: 200,
                headers: {{ "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" }},
                body: JSON.stringify(result)
            }}}});
        }}

        var imageUrl = result.result && result.result.data && result.result.data.output_url;
        if (typeof imageUrl !== "string") return respondError(502, "WORKER_OUTPUT_URL_MISSING");
        done({{ response: {{
            status: 200,
            headers: {{ "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" }},
            body: JSON.stringify({{ result: {{ data: {{ output_url: imageUrl }} }} }})
        }}}});
    }});
}})();
"""

    return None
