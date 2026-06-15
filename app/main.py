import streamlit as st
import json
from utils import extract_receipt

st.set_page_config(page_title="Smart Split Bill", page_icon="🧾", layout="wide")
st.title("Smart Split Bill")
st.caption("Upload struk belanja, ekstrak otomatis dengan AI, dan split tagihan ke beberapa orang.")

# ── Session state init ──
for key in ["receipt_data", "participants", "assignments"]:
    if key not in st.session_state:
        st.session_state[key] = None
if st.session_state.participants is None:
    st.session_state.participants = []
if st.session_state.assignments is None:
    st.session_state.assignments = {}

# ══════════════════════════════════════════
# STEP 1 — Upload & Extract

st.header("Step 1 — Upload Struk")
uploaded = st.file_uploader("Upload gambar struk", type=["jpg", "jpeg", "png"])

if uploaded:
    col1, col2 = st.columns([1, 2])
    with col1:
        st.image(uploaded, caption="Struk yang diupload", use_container_width=True)
    with col2:
        if st.button("Ekstrak dengan AI", use_container_width=True):
            with st.spinner("AI sedang membaca struk..."):
                try:
                    data = extract_receipt(uploaded.getvalue())
                    st.session_state.receipt_data = data
                    st.session_state.assignments = {}
                    st.success("Berhasil diekstrak!")
                except Exception as e:
                    st.error(f"Gagal ekstrak: {e}")

# ══════════════════════════════════════════
# STEP 2 — Show Extracted Data

if st.session_state.receipt_data:
    data = st.session_state.receipt_data

    st.header("Step 2 — Hasil Ekstraksi AI")
    
    items = data.get("items", [])
    st.subheader("Item Pembelian")
    st.dataframe(
        [{"Nama Item": i["name"], "Qty": i["qty"], "Harga Satuan": f"Rp {i['unit_price']:,}", "Total": f"Rp {i['total_price']:,}"} for i in items],
        use_container_width=True, hide_index=True
    )

    col1, col2, col3 = st.columns(3)
    col1.metric("Subtotal", f"Rp {data.get('subtotal', 0):,}")
    
    charges = data.get("additional_charges", [])
    total_charges = sum(c["amount"] for c in charges)
    charges_str = ", ".join([f"{c['name']}: Rp {c['amount']:,}" for c in charges]) if charges else "Tidak ada"
    col2.metric("Biaya Tambahan", f"Rp {total_charges:,}", delta=charges_str if charges else None)
    col3.metric("Total", f"Rp {data.get('total', 0):,}")

    # ══════════════════════════════════════════
    # STEP 3 — Participants

    st.header("Step 3 — Masukkan Nama Peserta")
    
    col1, col2 = st.columns([3, 1])
    with col1:
        new_name = st.text_input("Nama peserta", placeholder="Contoh: Budi", label_visibility="collapsed")
    with col2:
        if st.button("Tambah", use_container_width=True):
            if new_name.strip() and new_name.strip() not in st.session_state.participants:
                st.session_state.participants.append(new_name.strip())
                st.rerun()

    if st.session_state.participants:
        st.write("**Peserta:**", " · ".join([f"`{p}`" for p in st.session_state.participants]))
        if st.button("❌ Reset Peserta"):
            st.session_state.participants = []
            st.session_state.assignments = {}
            st.rerun()

    # ══════════════════════════════════════════
    # STEP 4 — Assign Items

    if st.session_state.participants:
        st.header("Step 4 — Assign Item ke Peserta")
        st.caption("Pilih siapa yang membayar untuk setiap item.")

        participants = st.session_state.participants

        for idx, item in enumerate(items):
            col1, col2 = st.columns([2, 2])
            with col1:
                st.write(f"**{item['name']}**")
                st.caption(f"Qty: {item['qty']} · Rp {item['unit_price']:,} · Total: Rp {item['total_price']:,}")
            with col2:
                selected = st.multiselect(
                    "Dibayar oleh:",
                    options=participants,
                    default=st.session_state.assignments.get(str(idx), []),
                    key=f"assign_{idx}",
                    label_visibility="collapsed"
                )
                st.session_state.assignments[str(idx)] = selected

        # ══════════════════════════════════════════
        # STEP 5 — Final Report

        st.header("Step 5 — Laporan Tagihan")

        if st.button("Hitung Tagihan", use_container_width=True, type="primary"):
            totals = {p: 0 for p in participants}

            # Split item costs
            for idx, item in enumerate(items):
                assigned = st.session_state.assignments.get(str(idx), [])
                if assigned:
                    share = item["total_price"] / len(assigned)
                    for person in assigned:
                        totals[person] += share

            # Split additional charges proportionally
            if charges and any(totals[p] > 0 for p in participants):
                item_total = data.get("subtotal", 0)
                for person in participants:
                    if item_total > 0:
                        proportion = totals[person] / item_total
                        totals[person] += total_charges * proportion

            grand_total = sum(totals.values())
            bill_total = data.get("total", 0)

            st.subheader("Ringkasan per Orang")
            cols = st.columns(len(participants))
            for i, person in enumerate(participants):
                cols[i].metric(person, f"Rp {totals[person]:,.0f}")

            st.divider()
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Tagihan Bill", f"Rp {bill_total:,}")
            col2.metric("Total Terhitung", f"Rp {grand_total:,.0f}")
            
            diff = abs(bill_total - grand_total)
            if diff < 1:
                col3.success("Jumlah cocok!")
            else:
                col3.warning(f"Selisih: Rp {diff:,.0f}")

            # Unassigned items warning
            unassigned = [items[int(idx)]["name"] for idx, assigned in st.session_state.assignments.items() if not assigned]
            if unassigned:
                st.warning(f"Item belum di-assign: {', '.join(unassigned)}")