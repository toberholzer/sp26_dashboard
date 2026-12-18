"""Entry point. Run from the project root:

    python -m streamlit run app.py
"""
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Traffic pollution and health",
    page_icon=":material/public:",
    layout="wide",  # the map needs the full width
)

# Always light. The page asks dark-mode browser extensions to leave it alone: Dark Reader
# reads the "darkreader-lock" tag, and others skip pages that declare a light-only colour
# scheme. (The dashboard's own colours, e.g. of the maps, are made for a light page.)
st.markdown("<style>.st-key-light_only { position: absolute !important; left: -10000px "
            "!important; height: 0 !important; overflow: hidden !important; }</style>",
            unsafe_allow_html=True)
with st.container(key="light_only"):
    components.html("""<script>
    (function () {
        var doc = window.parent.document;
        function meta(name, content) {
            if (doc.head.querySelector('meta[name="' + name + '"]')) { return; }
            var m = doc.createElement('meta');
            m.name = name;
            if (content) { m.content = content; }
            doc.head.appendChild(m);
        }
        meta('darkreader-lock');
        meta('color-scheme', 'only light');
        doc.documentElement.style.colorScheme = 'only light';
    })();
    </script>""", height=0)

PAGES = [
    st.Page("story/01_world_map.py", title="World map", icon=":material/public:", default=True),
]

st.navigation(PAGES).run()
