"""Generuje make/blueprints/02-bramka-mock-api-raport.blueprint.json – jeden aktywny scenariusz z jednym webhookiem:

  ?mock=invoice / ?mock=shipment  → udaje API Fakturowni i InPost ShipX (dla scenariusza 01),
  kind=weekly_report              → raport tygodniowy z projektu 1 (dashboard): sprawdza braki w zakładce
                                    "Magazyn", wysyła e-mail z PDF, wiadomość na Slacku i zapisuje wiersz KPI.

Dlaczego jeden scenariusz: plan Free w Make pozwala na 2 aktywne scenariusze, a aktywne muszą być
01 (zamówienia) i ten webhook. Po imporcie uzupełnij połączenia, ID arkusza, adres e-mail i webhook.
"""
import json
from pathlib import Path
SS = "TWOJE_ID_ARKUSZA"
GOOGLE = GMAIL = SLACK = None  # połączenia wybierasz po imporcie
REPORT_TO = "TWOJ_EMAIL@example.com"
OUT = Path(__file__).resolve().parent / "blueprints" / "02-bramka-mock-api-raport.blueprint.json"
JSON_H = [{"key": "Content-Type", "value": "application/json"}]

def d(x, y, name=None):
    m = {"designer": {"x": x, "y": y}}
    if name: m["designer"]["name"] = name
    return m

invoice = {"id": 4, "module": "gateway:WebhookRespond", "version": 1, "parameters": {},
  "filter": {"name": "Faktura (Fakturownia)", "conditions": [[{"a": "{{1.mock}}", "b": "invoice", "o": "text:equal"}]]},
  "mapper": {"body": "{\n  \"id\": {{2.doc_id}},\n  \"number\": \"FV/{{formatDate(now; \"YYYY/MM\")}}/{{2.doc_id}}\",\n  \"kind\": \"vat\",\n  \"status\": \"issued\",\n  \"buyer_name\": \"{{1.invoice.buyer_name}}\",\n  \"oid\": \"{{1.invoice.oid}}\",\n  \"view_url\": \"https://vitaforge-demo.fakturownia.pl/invoice/{{2.doc_id}}\"\n}", "status": "201", "headers": JSON_H},
  "metadata": d(900, -300)}
shipment = {"id": 5, "module": "gateway:WebhookRespond", "version": 1, "parameters": {},
  "filter": {"name": "Przesyłka (InPost ShipX)", "conditions": [[{"a": "{{1.mock}}", "b": "shipment", "o": "text:equal"}]]},
  "mapper": {"body": "{\n  \"id\": {{2.doc_id}},\n  \"status\": \"created\",\n  \"service\": \"{{1.service}}\",\n  \"tracking_number\": \"{{2.tracking}}\",\n  \"reference\": \"{{1.reference}}\"\n}", "status": "201", "headers": JSON_H},
  "metadata": d(900, -150)}

line = ("{{10.`0`}} {{10.`1`}}: stan w magazynie {{10.`5`}} szt."
        "{{if(10.`10`; \", status u dostawcy: \"; \"\")}}{{10.`10`}}{{if(10.`11`; \" \"; \"\")}}{{10.`11`}}")
stock_join = "{{join(map(11.array; \"line\"; \"sku\"; 1.stockout_skus); \"; \")}}"
report = [
  {"id": 10, "module": "google-sheets:filterRows", "version": 2, "parameters": {"__IMTCONN__": GOOGLE},
   "filter": {"name": "Raport tygodniowy (projekt 1)", "conditions": [[{"a": "{{1.kind}}", "b": "weekly_report", "o": "text:equal"}]]},
   "mapper": {"from": "drive", "limit": 100, "sheetId": "Magazyn", "spreadsheetId": SS, "tableFirstRow": "A1:Z1", "includesHeaders": True},
   "metadata": d(900, 50, "Magazyn (projekt 2)")},
  {"id": 11, "module": "builtin:BasicAggregator", "version": 1, "parameters": {"feeder": 10},
   "mapper": {"sku": "{{10.`0`}}", "line": line}, "metadata": d(1200, 50, "Stany produktów")},
  {"id": 12, "module": "util:SetVariables", "version": 1, "parameters": {},
   "mapper": {"scope": "roundtrip", "variables": [
     {"name": "stock_txt", "value": stock_join},
     {"name": "stock_html", "value": "{{if(1.stockout_skus; \"<div style='margin-top:10px;padding:10px 12px;background:#eef4fb;border-left:4px solid #2a78d6;font-size:13px'><b>Potwierdzenie z magazynu (automatyzacja zamówień):</b> \"; \"\")}}" + stock_join + "{{if(1.stockout_skus; \"</div>\"; \"\")}}"},
     {"name": "slack_stock", "value": "{{if(1.stockout_skus; \":package: Magazyn: \"; \"\")}}" + stock_join},
   ]}, "metadata": d(1500, 50, "Potwierdzenie braków")},
  {"id": 13, "module": "google-email:sendAnEmail", "version": 4, "parameters": {"__IMTCONN__": GMAIL},
   "mapper": {"to": [REPORT_TO],
              "subject": "Raport sprzedaży VitaForge {{1.week}}: {{1.revenue}} zł ({{1.revenue_change_pct}}% t/t), alerty krytyczne: {{1.critical_alerts}}",
              "bodyType": "rawHtml", "content": "{{replace(1.email_html; \"<!--MAKE_STOCK-->\"; 12.stock_html)}}",
              "attachments": [{"filename": "{{1.report_pdf.name}}", "data": "{{1.report_pdf.data}}"}]},
   "metadata": d(1800, 50, "E-mail z raportem PDF")},
  {"id": 14, "module": "slack:CreateMessage", "version": 4, "parameters": {"__IMTCONN__": SLACK},
   "mapper": {"channelWType": "manualy", "channel": "#sprzedaz", "text": "{{1.slack_text}}\n{{12.slack_stock}}"},
   "metadata": d(2100, 50, "Slack #sprzedaz")},
  {"id": 15, "module": "google-sheets:addRow", "version": 2, "parameters": {"__IMTCONN__": GOOGLE},
   "mapper": {"mode": "map", "sheetId": "KPI tygodniowe", "spreadsheetId": SS, "tableFirstRow": "A1:Z1",
              "valueInputOption": "USER_ENTERED", "insertUnformatted": False,
              "values": {"0": "{{1.week}}", "1": "{{1.date_from}}", "2": "{{1.date_to}}", "3": "{{1.revenue}}",
                         "4": "{{1.revenue_change_pct}}", "5": "{{1.orders}}", "6": "{{1.mer}}",
                         "7": "{{1.gross_margin_pct}}", "8": "{{1.contribution}}", "9": "{{1.critical_alerts}}",
                         "10": "{{12.stock_txt}}", "11": "{{formatDate(now; \"YYYY-MM-DD HH:mm\")}}"}},
   "metadata": d(2400, 50, "Historia KPI")},
  {"id": 16, "module": "gateway:WebhookRespond", "version": 1, "parameters": {},
   "mapper": {"status": "200", "headers": JSON_H, "body": "{\"status\": \"ok\", \"week\": \"{{1.week}}\"}"},
   "metadata": d(2700, 50, "Odpowiedź dla GitHub Actions")},
]
unknown = {"id": 6, "module": "gateway:WebhookRespond", "version": 1, "parameters": {},
  "filter": {"name": "Nieznane żądanie", "conditions": [[
     {"a": "{{1.mock}}", "b": "invoice", "o": "text:notequal"},
     {"a": "{{1.mock}}", "b": "shipment", "o": "text:notequal"},
     {"a": "{{1.kind}}", "b": "weekly_report", "o": "text:notequal"}]]},
  "mapper": {"body": "{\"error\": \"unknown request: mock={{1.mock}} kind={{1.kind}}\"}", "status": "400", "headers": JSON_H},
  "metadata": d(900, 300)}

name = "VitaForge · 02 Bramka webhooków: Mock API + raport tygodniowy"
bp = {"name": name, "flow": [
  {"id": 1, "module": "gateway:CustomWebHook", "version": 1, "parameters": {"hook": None, "maxResults": 1}, "mapper": {}, "metadata": d(0, 0)},
  {"id": 2, "module": "util:SetVariables", "version": 1, "parameters": {}, "mapper": {"scope": "roundtrip", "variables": [
     {"name": "doc_id", "value": "{{floor(random * 900000) + 100000}}"},
     {"name": "tracking", "value": "65{{formatDate(now; \"YYMMDDHHmmssSSS\")}}{{floor(random * 9000000) + 1000000}}"}]}, "metadata": d(300, 0)},
  {"id": 3, "module": "builtin:BasicRouter", "version": 1, "mapper": None, "metadata": d(600, 0),
   "routes": [{"flow": [invoice]}, {"flow": [shipment]}, {"flow": report}, {"flow": [unknown]}]}],
  "metadata": {"instant": True, "version": 1, "designer": {"orphans": []},
               "scenario": {"dlq": False, "dataloss": False, "maxErrors": 3, "autoCommit": True, "roundtrips": 1,
                            "sequential": False, "confidential": False, "freshVariables": False, "autoCommitTriggerLast": True}}}
if __name__ == "__main__":
    OUT.write_text(json.dumps(bp, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Zapisano {OUT.name}")
