class ResultFormatter:
    """Turns tool results into plain text for the offline provider. Only states what the tool returned."""

    @classmethod
    def format(cls, tool, r):
        if "error" in r:
            return f"I couldn't do that: {r['error']}"
        fn = getattr(cls, f"_{tool}", None)
        if fn:
            return fn(r)
        return "\n".join(f"{k}: {v}" for k, v in r.items())

    @staticmethod
    def help(names):
        return ("I can answer from live hospital data using these tools: " + ", ".join(n.replace("_", " ") for n in names) +
                ". Try: “How many patients are currently admitted?” or “Which medicines are running low?”")

    @staticmethod
    def _patients_registered(r):
        return f"{r['count']} patient(s) registered on {r['date']}."

    @staticmethod
    def _admitted_patients_count(r):
        return f"{r['count']} patient(s) are currently admitted."

    @staticmethod
    def _available_beds(r):
        lines = [f"{r['total_available']} bed(s) available."]
        lines += [f"- {w['ward']}: {', '.join(w['beds'])}" for w in r["wards"]]
        return "\n".join(lines)

    @staticmethod
    def _doctors_available_today(r):
        if not r["doctors"]:
            return f"No doctors have a schedule on {r['date']}."
        return f"Doctors scheduled on {r['date']}:\n" + "\n".join(f"- {d['name']} ({d['department']}), {d['hours']}, {d['free_slots']} free slot(s)" for d in r["doctors"])

    @staticmethod
    def _pending_lab_reports(r):
        s = f"{r['count']} lab order(s) are not yet verified."
        if r["by_status"]:
            s += " " + ", ".join(f"{k}: {v}" for k, v in r["by_status"].items()) + "."
        return s

    @staticmethod
    def _low_stock_medicines(r):
        if not r["items"]:
            return "No medicines are at or below their reorder level."
        return f"{len(r['items'])} medicine(s) are low:\n" + "\n".join(f"- {i['medicine']}: {i['available']} (reorder at {i['reorder_level']})" for i in r["items"][:15])

    @staticmethod
    def _revenue_summary(r):
        return (f"Between {r['from']} and {r['to']}: billed {r['billed']}, collected {r['collected']}, refunded {r['refunded']}, "
                f"net collected {r['net_collected']}.")

    @staticmethod
    def _pending_appointments(r):
        if not r["appointments"]:
            return f"No pending appointments on {r['date']}."
        return f"{r['count']} pending appointment(s) on {r['date']}:\n" + "\n".join(f"- {a['time']} {a['patient']} with {a['doctor']} ({a['status']})" for a in r["appointments"][:20])

    @staticmethod
    def _search_hospital_policies(r):
        if not r["matches"]:
            return "I found no hospital policy text matching that question."
        return "From the hospital knowledge base:\n" + "\n\n".join(f"[{m['title']}] {m['excerpt']}" for m in r["matches"])

    @staticmethod
    def _patient_summary(r):
        p = r["patient"]
        lines = [f"{p['name']} ({p['patient_id']}), {p['age']}y, {p['gender']}, blood group {p['blood_group']}."]
        lines.append("Allergies: " + (", ".join(f"{a['allergen']} ({a['severity']})" for a in r["allergies"]) or "none recorded"))
        lines.append("History: " + ("; ".join(h["condition"] for h in r["history"]) or "none recorded"))
        if r["current_admission"]:
            lines.append(f"Currently admitted: {r['current_admission']}")
        lines.append("Recent visits: " + ("; ".join(f"{v['date']} {v['department']} — {v['diagnosis'] or 'no diagnosis recorded'}" for v in r["recent_visits"]) or "none"))
        if r["abnormal_results"]:
            lines.append("Recent abnormal lab results: " + "; ".join(f"{a['parameter']} {a['value']} ({a['flag']})" for a in r["abnormal_results"]))
        lines.append("This is a record summary only, not a diagnosis or treatment recommendation.")
        return "\n".join(lines)

    @staticmethod
    def _operational_report(r):
        return "Operational snapshot:\n" + "\n".join(f"- {c['label']}: {c['value']}" for c in r["cards"]) + f"\n- Bed occupancy: {r['occupancy_percent']}%"

    @staticmethod
    def _propose_book_appointment(r):
        return f"{r['summary']}\nNothing is booked yet — please confirm or reject the pending action (#{r['pending_action_id']})."
