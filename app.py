
from datetime import date
import streamlit as st
from google import genai
from google.genai import types

st.title("Payment Reminder Agent (demo)")
st.caption("Dummy data only. Try: I am from Ravi Traders, invoice INV101")

INVOICES = st.session_state.setdefault("invoices", {
    "INV101": {"customer": "Ravi Traders", "amount": 25000,
               "currency": "INR", "due": "2026-12-10", "status": "open"}})
with st.sidebar.form("add_invoice", clear_on_submit=True):
    st.write("Add a test invoice")
    new_id = st.text_input("Invoice ID (e.g. INV500)").strip().upper()
    new_name = st.text_input("Customer name").strip()
    new_amount = st.number_input("Amount (INR)", min_value=1, value=1000)
    new_due = st.date_input("Due date")
    if st.form_submit_button("Add"):
        if not new_id or not new_name:
            st.error("Enter both invoice ID and name")
        elif new_id in INVOICES:
            st.error("This invoice ID already exists")
        else:
            INVOICES[new_id] = {"customer": new_name, "amount": new_amount,
                                "currency": "INR", "due": str(new_due), "status": "open"}
            st.success(f"Added {new_id} for {new_name}")
            
def get_invoice(invoice_id: str, customer_name: str) -> dict:
    """Look up an invoice. Needs the invoice ID and the caller's company name."""
    invoice = INVOICES.get(invoice_id.upper())
    if invoice is None or invoice["customer"].lower() != customer_name.strip().lower():
        return {"error": "Details could not be verified"}
    return invoice

def record_promise(invoice_id: str, customer_name: str, pay_date: str) -> str:
    """Record the date (YYYY-MM-DD) the customer promises to pay."""
    invoice = get_invoice(invoice_id, customer_name)
    if "error" in invoice:
        return invoice["error"]
    invoice["status"] = f"promised {pay_date}"
    return "Saved"

def raise_dispute(invoice_id: str, customer_name: str, reason: str) -> str:
    """Log a dispute and pass it to a human."""
    invoice = get_invoice(invoice_id, customer_name)
    if "error" in invoice:
        return invoice["error"]
    invoice["status"] = f"disputed: {reason}"
    return "Dispute logged; a team member will follow up"

PROMPT = f"""You are a polite collections assistant. Today is {date.today()}.
Ask for the invoice ID and the caller's company name before sharing details.
Never invent amounts. Never threaten. Use the tools for all facts and updates."""

if "chat" not in st.session_state:
    st.session_state.client = genai.Client(
        api_key=st.secrets["GOOGLE_API_KEY"],
        http_options={"api_version": "v1beta", "timeout": 30000})
    st.session_state.chat = st.session_state.client.chats.create(
        model="gemini-3.1-flash-lite",
        config=types.GenerateContentConfig(
            system_instruction=PROMPT,
            tools=[get_invoice, record_promise, raise_dispute]))
    st.session_state.history = []

for role, message in st.session_state.history:
    st.chat_message(role).write(message)

if text := st.chat_input("Type your message"):
    st.chat_message("user").write(text)
    try:
        reply = st.session_state.chat.send_message(text).text
    except Exception:
        reply = "The service is busy. Please try again in a minute."
    st.chat_message("assistant").write(reply)
    st.session_state.history += [("user", text), ("assistant", reply)]

st.sidebar.write("Demo records", INVOICES)
