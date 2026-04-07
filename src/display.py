import streamlit as st
from datetime import datetime
from storage import save_progress, append_update_log


def show_strategic_intent(data: dict):
    intent = data.get("strategic_intent") or data.get("core_mission", "")
    st.header("Strategic Intent")
    st.info(intent)


def show_pillars(data: dict):
    st.header("Strategic Pillars")
    pillars = data.get("pillars", [])

    for pillar in pillars:
        if isinstance(pillar, dict):
            name = pillar.get("name", "")
            tactics = pillar.get("tactics", [])
            indicators = pillar.get("success_indicators", [])
        else:
            name = pillar
            tactics = []
            indicators = []

        with st.expander(f"🔹 {name}", expanded=True):
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Implementation Tactics**")
                if tactics:
                    for t in tactics:
                        st.markdown(f"• {t}")
                else:
                    st.caption("No tactics extracted for this pillar.")
            with col2:
                st.markdown("**Success Indicators**")
                if indicators:
                    for i in indicators:
                        st.markdown(f"📈 {i}")
                else:
                    st.caption("No indicators extracted for this pillar.")

    # Old flat-format fallback
    flat_tactics = data.get("implementation_tactics", [])
    flat_indicators = data.get("success_indicators", [])
    if flat_tactics or flat_indicators:
        st.divider()
        col1, col2 = st.columns(2)
        with col1:
            if flat_tactics:
                st.subheader("Implementation Tactics")
                for t in flat_tactics:
                    st.markdown(f"• {t}")
        with col2:
            if flat_indicators:
                st.subheader("Success Indicators")
                for i in flat_indicators:
                    st.markdown(f"📈 {i}")


def show_accountability_map(data: dict):
    accountability = data.get("accountability_map", {})
    if not accountability:
        return

    st.header("Accountability Map")
    roles = ["Responsible", "Accountable", "Consulted", "Informed"]
    table_rows = []
    for pillar_name, raci in accountability.items():
        row = {"Pillar": pillar_name}
        for role in roles:
            people = raci.get(role, [])
            row[role] = ", ".join(people) if isinstance(people, list) else people
        table_rows.append(row)

    if table_rows:
        st.table(table_rows)


def _build_pillar_map(data: dict) -> dict:
    """Return {pillar_name: [tactics]} from either the new nested or old flat format."""
    pillar_map = {}
    for pillar in data.get("pillars", []):
        if isinstance(pillar, dict):
            name = pillar.get("name", "")
            tactics = pillar.get("tactics", [])
        else:
            name = pillar
            tactics = []
        if name:
            pillar_map[name] = tactics

    flat_tactics = data.get("implementation_tactics", [])
    if flat_tactics and not any(pillar_map.values()):
        pillar_map["General"] = flat_tactics

    return pillar_map


def _init_progress(data: dict, pillar_map: dict) -> dict:
    """
    Ensure session_state["progress"] is initialized from the loaded plan's JSON,
    resetting whenever a different plan is loaded.
    """
    loaded_filename = st.session_state.get("loaded_filename", "")

    if st.session_state.get("_progress_plan") != loaded_filename:
        st.session_state["progress"] = data.get("progress", {})
        st.session_state["_progress_plan"] = loaded_filename

    progress = st.session_state["progress"]

    # Fill in any pillars/tactics not yet tracked
    for pillar_name, tactics in pillar_map.items():
        progress.setdefault(pillar_name, {"completed": False, "tactics": {}})
        for tactic in tactics:
            progress[pillar_name]["tactics"].setdefault(tactic, {
                "percentage": 0,
                "completed": False,
                "comments": "",
            })

    return progress


def _pillar_pct(pillar_name: str, tactics: list, progress: dict) -> float:
    """Compute a pillar's completion % as the even average of its tactics."""
    p_data = progress.get(pillar_name, {})
    if p_data.get("completed"):
        return 100.0
    if not tactics:
        return 0.0
    tactic_pcts = [
        p_data.get("tactics", {}).get(t, {}).get("percentage", 0)
        for t in tactics
    ]
    return sum(tactic_pcts) / len(tactic_pcts)


def _persist(progress: dict):
    """Write progress back to the plan's JSON file and keep session state current."""
    st.session_state["progress"] = progress
    filename = st.session_state.get("loaded_filename")
    if filename:
        save_progress(filename, progress)


def _reset_reflection():
    """Clear reflection selections so the UI returns to the top of the section."""
    for key in ("reflection_pillar", "reflection_tactic"):
        st.session_state.pop(key, None)


def show_reflection(data: dict):
    st.header("🔄 Weekly Reflection")

    pillar_map = _build_pillar_map(data)
    if not pillar_map:
        st.caption("Analyze a plan first to enable reflections.")
        return

    progress = _init_progress(data, pillar_map)
    pillar_names = list(pillar_map.keys())

    # --- Overall project progress bar ---
    pillar_pcts = [_pillar_pct(n, pillar_map[n], progress) for n in pillar_names]
    overall = sum(pillar_pcts) / len(pillar_pcts) if pillar_pcts else 0.0

    st.markdown(f"**Overall Project Progress: {overall:.0f}%**")
    st.progress(overall / 100)

    # Per-pillar mini bars
    cols = st.columns(len(pillar_names))
    for i, pillar_name in enumerate(pillar_names):
        with cols[i]:
            label = pillar_name if len(pillar_name) <= 28 else pillar_name[:25] + "..."
            st.caption(label)
            st.progress(pillar_pcts[i] / 100)
            st.caption(f"{pillar_pcts[i]:.0f}%")

    st.divider()

    # --- Updater name (persists across the session) ---
    st.text_input("Your name", key="updater_name", placeholder="Enter your name before saving")

    st.divider()

    # --- Pillar selection ---
    pillar_options = ["— Select a pillar —"] + pillar_names
    selected_pillar = st.selectbox("Which pillar are you focusing on?", pillar_options, key="reflection_pillar")
    if selected_pillar == "— Select a pillar —":
        return

    p_data = progress[selected_pillar]

    # Complete / reopen pillar button (top-right)
    _, btn_col = st.columns([5, 1])
    with btn_col:
        def _log_pillar(action: str):
            name = st.session_state.get("updater_name", "").strip()
            if not name:
                st.warning("Please enter your name before saving.")
                return False
            entry = {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "updated_by": name,
                "pillar": selected_pillar,
                "tactic": "— All tactics —",
                "action": action,
                "percentage": 100 if action == "pillar completed" else None,
                "comments": "",
            }
            filename = st.session_state.get("loaded_filename")
            if filename:
                append_update_log(filename, entry)
            st.session_state["analysis_dict"].setdefault("updates_log", []).append(entry)
            return True

        if p_data.get("completed"):
            st.success("Complete")
            if st.button("↩ Reopen", key=f"reopen_{selected_pillar}"):
                if _log_pillar("pillar reopened"):
                    p_data["completed"] = False
                    _persist(progress)
                    _reset_reflection()
                    st.rerun()
        else:
            if st.button("✅ Complete Pillar", key=f"complete_pillar_{selected_pillar}"):
                if _log_pillar("pillar completed"):
                    p_data["completed"] = True
                    for tactic in pillar_map[selected_pillar]:
                        p_data["tactics"][tactic]["percentage"] = 100
                        p_data["tactics"][tactic]["completed"] = True
                    _persist(progress)
                    _reset_reflection()
                    st.rerun()

    # --- Tactic selection ---
    tactics = pillar_map[selected_pillar]
    if not tactics:
        st.caption("No tactics found for this pillar.")
        return

    tactic_options = ["— Select a tactic —"] + tactics
    selected_tactic = st.selectbox("Which tactic are you updating?", tactic_options, key="reflection_tactic")
    if selected_tactic == "— Select a tactic —":
        return

    t_data = p_data["tactics"][selected_tactic]

    # --- Progress slider + number input (synced) ---
    pct_key = f"pct__{selected_pillar}__{selected_tactic}"
    num_key = f"num__{selected_pillar}__{selected_tactic}"

    # Initialize both keys from saved data
    if pct_key not in st.session_state:
        st.session_state[pct_key] = t_data["percentage"]
    if num_key not in st.session_state:
        st.session_state[num_key] = t_data["percentage"]

    def _on_slider():
        st.session_state[num_key] = st.session_state[pct_key]

    def _on_number():
        st.session_state[pct_key] = st.session_state[num_key]

    col_slider, col_num = st.columns([5, 1])
    with col_slider:
        st.slider("Progress", 0, 100, key=pct_key, format="%d%%", on_change=_on_slider)
    with col_num:
        st.number_input(
            "%",
            min_value=0,
            max_value=100,
            step=1,
            key=num_key,
            on_change=_on_number,
        )

    comments_key = f"comments__{selected_pillar}__{selected_tactic}"
    st.text_area(
        "Comments",
        value=t_data.get("comments", ""),
        placeholder="What happened this week? Any blockers?",
        key=comments_key,
    )

    # Completed badge
    if t_data.get("completed"):
        st.success("This tactic is marked complete.")

    def _log(action: str):
        name = st.session_state.get("updater_name", "").strip()
        if not name:
            st.warning("Please enter your name before saving.")
            return False
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "updated_by": name,
            "pillar": selected_pillar,
            "tactic": selected_tactic,
            "action": action,
            "percentage": st.session_state[pct_key],
            "comments": st.session_state.get(comments_key, ""),
        }
        filename = st.session_state.get("loaded_filename")
        if filename:
            append_update_log(filename, entry)
        st.session_state["analysis_dict"].setdefault("updates_log", []).append(entry)
        return True

    save_col, complete_col, _ = st.columns([1, 1, 3])
    with save_col:
        if st.button("💾 Save Update", key=f"save__{selected_pillar}__{selected_tactic}"):
            if _log("update"):
                t_data["percentage"] = st.session_state[pct_key]
                t_data["comments"] = st.session_state.get(comments_key, "")
                _persist(progress)
                _reset_reflection()
                st.rerun()

    with complete_col:
        if not t_data.get("completed"):
            if st.button("✅ Complete Tactic", key=f"complete_tactic__{selected_pillar}__{selected_tactic}"):
                if _log("tactic completed"):
                    t_data["completed"] = True
                    t_data["percentage"] = st.session_state[pct_key]
                    t_data["comments"] = st.session_state.get(comments_key, "")
                    _persist(progress)
                    _reset_reflection()
                    st.rerun()
        else:
            if st.button("↩ Reopen Tactic", key=f"reopen_tactic__{selected_pillar}__{selected_tactic}"):
                if _log("tactic reopened"):
                    t_data["completed"] = False
                    _persist(progress)
                    _reset_reflection()
                    st.rerun()


def _action_label(action: str) -> str:
    return {
        "update": "Progress Update",
        "tactic completed": "Tactic Completed",
        "tactic reopened": "Tactic Reopened",
        "pillar completed": "Pillar Completed",
        "pillar reopened": "Pillar Reopened",
    }.get(action, action.title())


def _action_icon(action: str) -> str:
    return {
        "update": "🔄",
        "tactic completed": "✅",
        "tactic reopened": "↩️",
        "pillar completed": "🏁",
        "pillar reopened": "↩️",
    }.get(action, "📝")


def show_updates_log(data: dict):
    log = data.get("updates_log", [])
    plan_name = data.get("plan_name", "This Plan")

    st.header("📋 Past Updates")

    if not log:
        st.caption("No updates recorded yet.")
        return

    _, btn_col = st.columns([4, 1])
    with btn_col:
        generate = st.button("📄 Generate Report", key="generate_report")

    if generate:
        st.session_state["show_report"] = not st.session_state.get("show_report", False)

    if st.session_state.get("show_report", False):
        _show_report(plan_name, log)
        st.divider()

    for entry in reversed(log):
        action = entry.get("action", "update")
        icon = _action_icon(action)
        label = _action_label(action)

        with st.expander(
            f"{icon} {entry.get('timestamp', '')}  ·  {entry.get('updated_by', 'Unknown')}  ·  {label}",
            expanded=False,
        ):
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**Pillar:** {entry.get('pillar', '—')}")
                st.markdown(f"**Tactic:** {entry.get('tactic', '—')}")
            with col2:
                pct = entry.get("percentage")
                st.markdown(f"**Progress at save:** {pct}%" if pct is not None else "**Progress at save:** —")
                st.markdown(f"**Action:** {label}")
            if entry.get("comments"):
                st.markdown(f"**Comments:** {entry['comments']}")


def _show_report(plan_name: str, log: list):
    st.markdown(
        f"""
        <div style="
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            border-radius: 12px;
            padding: 32px 36px;
            margin-bottom: 8px;
        ">
            <h2 style="color: #e0e0e0; margin: 0 0 4px 0; font-size: 1.6rem;">Strategy Update Report</h2>
            <p style="color: #a0a0c0; margin: 0; font-size: 0.95rem;">{plan_name}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Group entries by pillar
    from collections import defaultdict
    by_pillar = defaultdict(list)
    for entry in log:
        by_pillar[entry.get("pillar", "General")].append(entry)

    for pillar_name, entries in by_pillar.items():
        st.markdown(f"### 🔹 {pillar_name}")

        for entry in reversed(entries):
            action = entry.get("action", "update")
            icon = _action_icon(action)
            label = _action_label(action)
            name = entry.get("updated_by", "Unknown")
            ts = entry.get("timestamp", "")
            tactic = entry.get("tactic", "—")
            pct = entry.get("percentage")
            comments = entry.get("comments", "")

            pct_display = f"{pct}%" if pct is not None else "—"
            bg = "#1e3a2f" if "completed" in action else "#2a2a2a"
            border = "#2ecc71" if "completed" in action else "#555"

            comment_html = (
                f'<p style="color:#ccc; margin: 6px 0 0 0; font-style: italic;">"{comments}"</p>'
                if comments else ""
            )

            st.markdown(
                f"""
                <div style="
                    background: {bg};
                    border-left: 4px solid {border};
                    border-radius: 8px;
                    padding: 14px 18px;
                    margin: 8px 0;
                ">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <span style="font-weight:600; color:#e0e0e0;">{icon} {tactic}</span>
                        <span style="color:#888; font-size:0.82rem;">{ts}</span>
                    </div>
                    <div style="margin-top: 6px; display:flex; gap: 20px; flex-wrap: wrap;">
                        <span style="color:#a0c4ff; font-size:0.88rem;">👤 {name}</span>
                        <span style="color:#a0c4ff; font-size:0.88rem;">📌 {label}</span>
                        <span style="color:#a0c4ff; font-size:0.88rem;">📊 {pct_display}</span>
                    </div>
                    {comment_html}
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("")  # spacing between pillars


def show_plan(data: dict):
    """Render the full plan in the correct order."""
    show_strategic_intent(data)
    st.divider()
    show_pillars(data)
    st.divider()
    show_accountability_map(data)
    st.divider()
    show_reflection(data)
    st.divider()
    show_updates_log(data)

    with st.expander("View Raw JSON"):
        st.json(data)
