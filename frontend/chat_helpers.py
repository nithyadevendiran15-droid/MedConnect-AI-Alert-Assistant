
def get_chat_history_key(alert_id):
    """
    Return a separate conversation storage key for each CRM alert.
    """
    return f"chat_history_{alert_id}"
