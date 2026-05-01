import frappe

class PaymentSettlement:
    def __init__(self, d2d_id):
        self.d2d_id = d2d_id
        self.demand_master_data = []
        self.credit_master_data = []

    def fetch_demand_data(self):
        # print(f"Fetching demand data for d2d_id: {self.d2d_id}")
        self.demand_master_data = frappe.get_all(
            'D2D Demand Master',
            filters={'d2did': self.d2d_id, 'clear': False},  # Fetch only uncleared demands
            fields=["name", "arrear_balance", "settlement_arrear", "arrear_fees", "balance_fees", "settlement_fees"],
            order_by="creation asc"
        )
        # print(f"Fetched {len(self.demand_master_data)} demand records for d2d_id {self.d2d_id}.")

    def fetch_credit_data(self):
        # print(f"Fetching credit data for d2d_id: {self.d2d_id}")
        self.credit_master_data = frappe.get_all(
            'D2D Credit Master',
            filters={'d2did': str(self.d2d_id)},  # Fetch only uncleared credits
            fields=["name", "balance_credit"],
            order_by="creation asc"
        )
        # print(f"Fetched {len(self.credit_master_data)} credit records for d2d_id {self.d2d_id}.")

    def settle_arrears_and_fees(self):
        self.fetch_demand_data()
        self.fetch_credit_data()

        # Calculate total available credit
        total_credit = sum(float(credit['balance_credit'] or 0) for credit in self.credit_master_data)
        # print(f"Total available credit: {total_credit}")

        # Settle arrear balances
        for demand in self.demand_master_data:
            if total_credit <= 0:
                break

            arrear_balance = float(demand['arrear_balance'] or 0)
            settlement_arrear = float(demand['settlement_arrear'] or 0)
            arrear_fees = float(demand['arrear_fees'] or 0)

            if arrear_balance > 0:
                settle_amount = min(total_credit, arrear_balance)
                if settlement_arrear + settle_amount > arrear_fees:
                    settle_amount = arrear_fees - settlement_arrear

                total_credit -= settle_amount
                arrear_balance -= settle_amount
                settlement_arrear += settle_amount

                frappe.db.set_value('D2D Demand Master', demand['name'], {
                    'arrear_balance': arrear_balance,
                    'settlement_arrear': settlement_arrear
                })

                if arrear_balance == 0:
                    frappe.db.set_value('D2D Demand Master', demand['name'], 'clear', True)
                    print(f"Demand {demand['name']} marked as clear")

                # print(f"Settled {settle_amount} for demand {demand['name']}, remaining arrear_balance={arrear_balance}, settlement_arrear={settlement_arrear}, remaining total_credit={total_credit}")

        # Settle fees with remaining credit
        for demand in self.demand_master_data:
            if total_credit <= 0:
                break

            balance_fees = float(demand['balance_fees'] or 0)
            settlement_fees = float(demand['settlement_fees'] or 0)

            if balance_fees > 0:
                settle_amount = min(total_credit, balance_fees)
                total_credit -= settle_amount
                balance_fees -= settle_amount
                settlement_fees += settle_amount

                frappe.db.set_value('D2D Demand Master', demand['name'], {
                    'balance_fees': balance_fees,
                    'settlement_fees': settlement_fees
                })

                if balance_fees == 0:
                    frappe.db.set_value('D2D Demand Master', demand['name'], 'clear', True)
                    print(f"Demand {demand['name']} marked as clear for fees")

                # print(f"Settled {settle_amount} for fees of demand {demand['name']}, remaining balance_fees={balance_fees}, settlement_fees={settlement_fees}, remaining total_credit={total_credit}")

        # Update credit records
        for i, credit in enumerate(self.credit_master_data):
            if i == len(self.credit_master_data) - 1:
                # Set remaining credit in the latest credit entry
                frappe.db.set_value('D2D Credit Master', credit['name'], 'balance_credit', total_credit)
                if total_credit == 0:
                    frappe.db.set_value('D2D Credit Master', credit['name'])
                # print(f"Updated latest credit {credit['name']} with remaining balance_credit={total_credit}")
            else:
                # Set balance credit to zero for other entries
                frappe.db.set_value('D2D Credit Master', credit['name'], 'balance_credit', 0)
                frappe.db.set_value('D2D Credit Master', credit['name'])
                # print(f"Cleared credit {credit['name']}")

        frappe.db.commit()
        # print("Changes committed successfully.")





# def trigger_settlement(doc, method):
#     """Trigger settlement process when a new credit or debit entry is created."""
#     try:
#         d2d_id = doc.d2did
#         print(f"Enqueuing settlement for D2D ID: {d2d_id} as a long job")
#         # Enqueue the settlement process as a long-running background job
#         frappe.enqueue(
#             'your_app_name.your_module_name.run_settlement',
#             d2d_id=d2d_id,
#             queue='long',  # Specify the queue for long jobs
#             timeout=6000,  # Set a higher timeout for long jobs
#             is_async=True
#         )
#     except Exception as e:
#         frappe.log_error(message=str(e), title="Error in trigger_settlement")
#         print(f"Error in trigger_settlement: {str(e)}")

# def run_settlement(d2d_id):
#     """Run the settlement process."""
#     try:
#         settlement = PaymentSettlement(d2d_id)
#         settlement.settle_arrears_and_fees()
#     except Exception as e:
#         frappe.log_error(message=str(e), title="Error in run_settlement")
#         print(f"Error in run_settlement: {str(e)}")


# def run_settlement(d2d_id):
#     settlement = PaymentSettlement(d2d_id)
#     settlement.settle_arrears_and_fees()



