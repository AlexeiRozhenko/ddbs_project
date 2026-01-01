import os
from urllib.parse import urlencode

import requests
import streamlit as st

# =========================
# Config
# =========================
API_BASE_URL = os.environ.get("API_BASE_URL", "http://127.0.0.1:8000")
TIMEOUT = 20

st.set_page_config(page_title="News UI", layout="wide")


# =========================
# Helpers
# =========================
def api_get(path: str, params: dict | None = None):
    """GET wrapper with basic error handling."""
    url = f"{API_BASE_URL}{path}"
    try:
        resp = requests.get(url, params=params or {}, timeout=TIMEOUT)
        if resp.status_code >= 400:
            # Try parse JSON error (if any)
            try:
                detail = resp.json()
            except Exception:
                detail = resp.text
            raise RuntimeError(f"HTTP {resp.status_code}: {detail}")
        return resp.json()
    except requests.RequestException as e:
        raise RuntimeError(f"Request failed: {e}") from e


def clean_params(d: dict) -> dict:
    """Drop None/empty values to mimic how your API expects filters."""
    out = {}
    for k, v in d.items():
        if v is None:
            continue
        if isinstance(v, str) and v.strip() == "":
            continue
        out[k] = v
    return out


def pager_controls(default_limit=10):
    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        limit = st.number_input("limit", min_value=1, max_value=100, value=default_limit, step=1)
    with c2:
        skip = st.number_input("skip", min_value=0, value=0, step=int(limit))
    with c3:
        st.caption("Tip: skip — offset, limit — page size.")
    return int(skip), int(limit)


def render_article_card(article: dict):
    """Pretty rendering of one article dict from /articles or joined results."""
    title = article.get("title") or f"aid={article.get('aid')}"
    meta = f"aid={article.get('aid')} | category={article.get('category')} | language={article.get('language')} | timestamp={article.get('timestamp')}"
    st.subheader(title)
    st.caption(meta)

    if article.get("abstract"):
        st.write(article["abstract"])

    # images is a list of presigned URLs in your response
    images = article.get("image") or []
    if isinstance(images, list) and images:
        st.image(images, use_container_width=True)

    video = article.get("video")
    if isinstance(video, str) and video.strip():
        # streamlit supports urls
        st.video(video)

    text = article.get("text")
    if isinstance(text, str) and text.strip():
        with st.expander("Article text", expanded=False):
            st.write(text)

    # tags/authors if present
    cols = st.columns(2)
    with cols[0]:
        if article.get("articleTags"):
            st.write("**Tags:**", article["articleTags"])
    with cols[1]:
        if article.get("authors"):
            st.write("**Authors:**", article["authors"])

    st.divider()


# =========================
# Sidebar Navigation
# =========================
st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Page",
    ["Health", "Users", "Articles", "Popular", "Reads", "Be-Read"],
    index=0
)

st.sidebar.markdown("---")
st.sidebar.write("API:", API_BASE_URL)


# =========================
# Pages
# =========================
if page == "Health":
    st.title("Health")
    if st.button("Check /liveness"):
        try:
            # /liveness returns empty body; requests.json() would fail => call raw
            url = f"{API_BASE_URL}/liveness"
            r = requests.get(url, timeout=TIMEOUT)
            st.success(f"OK: {r.status_code}")
        except Exception as e:
            st.error(str(e))

    st.markdown("Can open Swagger: ")
    st.code(f"{API_BASE_URL}/docs", language="text")


elif page == "Users":
    st.title("Users")

    with st.form("users_filters"):
        c1, c2, c3, c4 = st.columns(4)

        with c1:
            id_ = st.text_input("id (Mongo id string)")

            uid = st.number_input("uid", min_value=0, value=0, step=1)
            uid_enabled = st.checkbox("use uid filter", value=False)

            obtainedCredits = st.number_input("obtainedCredits", min_value=0, value=0, step=1)
            obtainedCredits_enabled = st.checkbox("use obtainedCredits filter", value=False)

        with c2:
            name = st.text_input("name")
            gender = st.text_input("gender")
            grade = st.text_input("grade")

        with c3:
            email = st.text_input("email")
            phone = st.text_input("phone")
            dept = st.text_input("dept")

        with c4:
            language = st.text_input("language")
            region = st.text_input("region")
            role = st.text_input("role")
            preferTags = st.text_input("preferTags (string)")

        skip, limit = pager_controls(default_limit=10)
        submitted = st.form_submit_button("Search")

    if submitted:
        params = {
            "id": id_,
            "uid": int(uid) if uid_enabled else None,
            "name": name,
            "gender": gender,
            "email": email,
            "phone": phone,
            "dept": dept,
            "grade": grade,
            "language": language,
            "region": region,
            "role": role,
            "preferTags": preferTags,
            "obtainedCredits": int(obtainedCredits) if obtainedCredits_enabled else None,
            "skip": skip,
            "limit": limit,
        }
        params = clean_params(params)

        try:
            data = api_get("/users", params=params)
            st.write(f"Found (in this page): {len(data)}")
            st.dataframe(data, use_container_width=True)
        except Exception as e:
            st.error(str(e))


elif page == "Articles":
    st.title("Articles")

    with st.form("articles_filters"):
        c1, c2, c3 = st.columns(3)
        with c1:
            id_ = st.text_input("id (Mongo id string)")
            aid = st.number_input("aid", min_value=0, value=0, step=1)
            aid_enabled = st.checkbox("use aid filter", value=False)
        with c2:
            title = st.text_input("title")
            category = st.text_input("category")
        with c3:
            language = st.text_input("language")
            timestamp = st.text_input("timestamp (string)")

        skip, limit = pager_controls(default_limit=10)
        submitted = st.form_submit_button("Search")

    if submitted:
        params = {
            "id": id_,
            "aid": int(aid) if aid_enabled else None,
            "timestamp": timestamp,
            "title": title,
            "category": category,
            "language": language,
            "skip": skip,
            "limit": limit,
        }
        params = clean_params(params)

        try:
            rows = api_get("/articles", params=params)
            st.write(f"Found (in this page): {len(rows)}")

            for a in rows:
                render_article_card(a)

        except Exception as e:
            st.error(str(e))


elif page == "Popular":
    st.title("Popular")

    with st.form("popular_filters"):
        c1, c2 = st.columns(2)
        with c1:
            temporalGranularity = st.text_input("temporalGranularity")
        with c2:
            timestamp = st.number_input(
                "timestamp (ms)",
                min_value=0,
                value=1506988800000,
                step=1000
            )

        submitted = st.form_submit_button("Load popular")

    if submitted:
        params = clean_params({
            "temporalGranularity": temporalGranularity,
            "timestamp": int(timestamp),
        })

        try:
            rows = api_get("/popular", params=params)
            st.write(f"Got: {len(rows)}")
            for a in rows:
                render_article_card(a)
        except Exception as e:
            st.error(str(e))


elif page == "Reads":
    st.title("Reads")

    with st.form("reads_filters"):
        c1, c2 = st.columns(2)
        with c1:
            user_id = st.text_input("user_id (string id from user.id)")
        with c2:
            st.caption("Important: filters by user.id (string), not by uid (number).")

        skip, limit = pager_controls(default_limit=10)
        submitted = st.form_submit_button("Search")

    if submitted:
        params = clean_params({
            "user_id": user_id,
            "skip": skip,
            "limit": limit,
        })

        try:
            rows = api_get("/reads", params=params)
            st.write(f"Found (in this page): {len(rows)}")

            for r in rows:
                st.write("### Read event")
                st.json({
                    "readTimeLength": r.get("readTimeLength"),
                    "agreeOrNot": r.get("agreeOrNot"),
                    "commentOrNot": r.get("commentOrNot"),
                    "shareOrNot": r.get("shareOrNot"),
                })

                user = r.get("user") or {}
                if user:
                    with st.expander("User", expanded=False):
                        st.json(user)

                article = r.get("article") or {}
                if article:
                    render_article_card(article)
                else:
                    st.divider()

        except Exception as e:
            st.error(str(e))


elif page == "Be-Read":
    st.title("Be-Read")

    with st.form("beread_filters"):
        c1, c2 = st.columns(2)
        with c1:
            aid = st.number_input("aid", min_value=0, value=0, step=1)
            aid_enabled = st.checkbox("use aid filter", value=False)
        with c2:
            category = st.text_input("category")

        skip, limit = pager_controls(default_limit=10)
        submitted = st.form_submit_button("Search")

    if submitted:
        params = clean_params({
            "aid": int(aid) if aid_enabled else None,
            "category": category,
            "skip": skip,
            "limit": limit,
        })

        try:
            rows = api_get("/be-read", params=params)
            st.write(f"Found (in this page): {len(rows)}")

            for row in rows:
                st.write("### Stats")
                st.json({
                    "readNum": row.get("readNum"),
                    "commentNum": row.get("commentNum"),
                    "agreeNum": row.get("agreeNum"),
                    "shareNum": row.get("shareNum"),
                })

                article = row.get("article") or {}
                if article:
                    render_article_card(article)
                else:
                    st.divider()

        except Exception as e:
            st.error(str(e))