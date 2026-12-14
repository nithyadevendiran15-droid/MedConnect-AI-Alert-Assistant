
import streamlit as st


def scroll_to_top_if_view_changed(view_key: str) -> None:
    """
    Reset the main Streamlit scroll position only
    when the navigation destination changes.
    """

    previous_view = st.session_state.get("_last_rendered_view")

    if previous_view == view_key:
        return

    st.session_state["_last_rendered_view"] = view_key

    st.html(
        """
        <script>
        (() => {
            const resetScroll = () => {
                const main = document.querySelector(
                    'main[data-testid="stMain"]'
                );

                if (main) {
                    main.scrollTop = 0;
                    main.scrollTo(0, 0);
                }
            };

            requestAnimationFrame(() => {
                resetScroll();
                requestAnimationFrame(resetScroll);
            });

            setTimeout(resetScroll, 200);
            setTimeout(resetScroll, 500);
        })();
        </script>
        """,
        unsafe_allow_javascript=True,
    )
