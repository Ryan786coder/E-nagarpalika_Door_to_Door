import frappe
from frappe.utils import add_days, get_first_day, today, getdate, cint, nowdate
from door_to_door.utils.d2d_bill_calculation import d2d_bill_create
from frappe.utils import flt


class D2DTaxCalculator:
    def __init__(
        self, ulb_list=[], month_date=None, month=None, year=None, reference=None
    ) -> None:
        self.today_date = month_date if month_date else getdate(today())
        self.month = month
        self.year = year
        self.ulb_list = ulb_list
        self.ulb = ulb_list[0] if ulb_list else None
        self.ulb_map_doc = {}
        self.total_consumer = 0
        self.reference = reference

        if self.ulb:
            self.check_ulb_billing_cycle()

    def check_ulb_billing_cycle(self):
        billing_cycles = {
            "Yearly": [4],  # Yearly billing in April
            "Monthly": [
                1,
                2,
                3,
                4,
                5,
                6,
                7,
                8,
                9,
                10,
                11,
                12,
            ],  # Monthly for all months
        }

        filters_d2d = {}
        filters_ulb = {}

        if len(self.ulb_list):
            filters_d2d["ulb"] = ["in", self.ulb_list]
            filters_ulb["name"] = ["in", self.ulb_list]

        # Get ULB mappings for D2D
        ulb_mappings = frappe.get_all(
            "D2D Billing Period Mapping",
            fields=["ulb", "billing_period"],
            filters=filters_ulb,
        )

        for ulb in ulb_mappings:
            self.ulb_map_doc[ulb.ulb] = ulb
        self.process_d2d_connections(filters_d2d)

    def process_d2d_connections(self, filters_d2d):
        # Fetch all D2D connections for the given ULB
        d2d_connections = batch_process(batch_size=2500, filters_d2d=filters_d2d)
        self.total_consumer = len(d2d_connections)

        posting_date = add_days(
            get_first_day(self.today_date, d_months=0, as_str=1), -1
        )
        due_date = add_days(
            posting_date,
            30,  # Default 30 days due date
        )
        frappe.enqueue(
            self.create_d2d_bills,
            d2d_connections=d2d_connections,
            posting_date=posting_date,
            due_date=due_date,
            timeout=10000,
            queue="long",
        )

    def create_d2d_bills(self, posting_date, due_date, d2d_connections):
        for conn in d2d_connections:
            try:
                d2d_bill_create(conn, posting_date, due_date, self.month, self.year)
            except Exception as e:
                self.d2d_error_log(
                    "create_d2d_bills",
                    frappe.get_traceback(),
                    conn.name,
                    conn.ulb,
                    self.reference,
                )
        
        # Process demand creation in batches
        batch_size = 500
        for i in range(0, len(d2d_connections), batch_size):
            batch = d2d_connections[i : i + batch_size]
            frappe.enqueue(
                self._initiate_demand_creation,
                d2d_batch=batch,
                posting_date=posting_date,
                due_date=due_date,
                timeout=10000,
                queue="long",
            )

    def _initiate_demand_creation(self, d2d_batch, posting_date, due_date):
        for conn in d2d_batch:
            try:
                # Check if bill already exists
                if not frappe.db.exists(
                    "D2D Bill",
                    {
                        "ulb": conn.ulb,
                        "d2d_id": conn.name,
                        "month": str(self.month),
                        "assessment_year": self.year,
                        "reversed": 0,
                    },
                ):
                    # Calculate fees based on connection details
                    total_fees = self.calculate_d2d_fees(conn)
                    
                    if total_fees > 0:
                        self.create_demand(conn, total_fees, posting_date, due_date)
                    else:
                        self.d2d_failed_demand_log(
                            {
                                "ulb": conn.ulb,
                                "d2did": conn.name,
                                "type": "Fees",
                                "reference_name": self.reference,
                                "posting_date": posting_date,
                                "zmonth": str(self.month),
                                "fiscal_error": self.year,
                                "status": "Failed",
                                "error": "Zero fees",
                                "traceback": "Zero fees: Configuration not found",
                            }
                        )

            except Exception as e:
                self.d2d_error_log(
                    "_initiate_demand_creation",
                    frappe.get_traceback(),
                    conn.name,
                    conn.ulb,
                    self.reference,
                )

    def calculate_d2d_fees(self, conn):
        """Calculate D2D fees based on connection details"""
        try:
            # Basic rate calculation - can be enhanced based on specific requirements
            rate = flt(conn.get("rate", 0))
            usage_factor_quantity = flt(conn.get("usage_factor_quantity", 1))
            no_of_household = cint(conn.get("no_of_household", 1))
            
            # Calculate total fees
            total_fees = rate * usage_factor_quantity * no_of_household
            return total_fees
        except Exception:
            return 0

    def create_demand(self, conn, total_fees, posting_date, due_date):
        try:
            demand_doc = frappe.get_doc(
                {
                    "doctype": "D2D Demand Master",
                    "ulb": conn.ulb,
                    "d2did": conn.name,
                    "posting_date": posting_date,
                    "due_date": due_date,
                    "zone": conn.zone,
                    "ward": conn.ward,
                    "fees_type": "FEES",
                    "amount": total_fees,
                    "ass_year": self.year,
                    "zmonth": str(self.month),
                    "reason": "Automated",
                    "system_generated": 1,
                    "demand_generation_method": "Auto Generated",
                    "status": "Unpaid",
                }
            )
            demand_doc.flags.ignore_links = True
            demand_doc.insert(ignore_permissions=True)
        except Exception as e:
            self.d2d_failed_demand_log(
                {
                    "ulb": conn.ulb,
                    "d2did": conn.name,
                    "type": "Fees",
                    "reference_name": self.reference,
                    "posting_date": posting_date,
                    "zmonth": str(self.month),
                    "fiscal_error": self.year,
                    "status": "Failed",
                    "error": str(e),
                    "traceback": frappe.get_traceback(),
                }
            )

    def d2d_error_log(self, function_name, traceback, d2d_id, ulb, reference):
        """Log D2D errors"""
        try:
            frappe.get_doc({
                "doctype": "Door To Door Error Log",
                "function_name": function_name,
                "traceback": traceback,
                "d2d_id": d2d_id,
                "ulb": ulb,
                "reference": reference,
            }).insert(ignore_permissions=True)
        except Exception:
            pass

    def d2d_failed_demand_log(self, log_data):
        """Log failed demand creation"""
        try:
            frappe.get_doc({
                "doctype": "Door To Door Demand Settlement Log",
                **log_data
            }).insert(ignore_permissions=True)
        except Exception:
            pass


@frappe.whitelist()
def calculate_d2d_bill_logs():
    D2DTaxCalculator()


@frappe.whitelist()
def calculate_d2d_bill_logs_on_ulbs(ulb_list, date, month=None, year=None, reference=None):
    tax_obj = D2DTaxCalculator(ulb_list, date, month, year, reference)
    return {
        "total_consumer": tax_obj.total_consumer,
    }


def batch_process(batch_size=2500, filters_d2d={}):
    # Fetch all the D2D connection data at once
    data = frappe.get_all(
        "D2D Connection",
        filters=filters_d2d,
        fields=[
            "name",
            "property_type",
            "connection_type",
            "ulb",
            "zone",
            "ward",
            "colony",
            "colony_name",
            "rate",
            "rate_zone",
            "rate_type",
            "usage_factor",
            "usage_factor_quantity",
            "no_of_household",
            "house_number_in_english",
            "localityin_english",
            "city",
            "postal_code",
            "applicant_name_in_english",
            "mobile_number",
            "aadhaar_number",
            "start_date",
        ],
    )
    return data