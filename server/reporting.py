"""
PDF and XLSX report generation for Payment Reconciliation Demo
Uses ReportLab for PDF and pandas/XlsxWriter for Excel reports
"""
import os
import uuid
from datetime import datetime
from typing import Dict, Any, List
import pandas as pd
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus.flowables import HRFlowable
import logging

from db import get_db
from config import Config

def generate_report(report_format: str) -> Dict[str, Any]:
    """
    Generate reconciliation report in specified format
    
    Args:
        report_format: 'pdf' or 'xlsx'
    
    Returns:
        Dictionary with file_path and run_id
    """
    # Generate unique run ID
    run_id = str(uuid.uuid4())
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Ensure report directory exists
    Config.ensure_directories()
    
    if report_format.lower() == 'pdf':
        file_path = _generate_pdf_report(run_id, timestamp)
    elif report_format.lower() == 'xlsx':
        file_path = _generate_xlsx_report(run_id, timestamp)
    else:
        raise ValueError(f"Unsupported report format: {report_format}")
    
    return {
        'file_path': os.path.abspath(file_path),
        'run_id': run_id,
        'timestamp': timestamp
    }

def _generate_pdf_report(run_id: str, timestamp: str) -> str:
    """Generate PDF report using ReportLab"""
    filename = f"reconciliation_report_{timestamp}.pdf"
    file_path = os.path.join(Config.REPORT_DIR, filename)
    
    # Get report data
    data = _get_report_data()
    
    # Create PDF document
    doc = SimpleDocTemplate(file_path, pagesize=A4)
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        spaceAfter=30,
        alignment=TA_CENTER
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        spaceAfter=12,
        spaceBefore=20
    )
    
    # Build document content
    content = []
    
    # Title
    content.append(Paragraph("Payment Reconciliation Report", title_style))
    content.append(Spacer(1, 12))
    
    # Report info
    report_info = f"""
    <b>Generated:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br/>
    <b>Run ID:</b> {run_id}
    """
    content.append(Paragraph(report_info, styles['Normal']))
    content.append(Spacer(1, 20))
    content.append(HRFlowable(width="100%"))
    
    # Summary section
    content.append(Paragraph("Summary", heading_style))
    
    summary_data = [
        ['Metric', 'Count', 'Amount'],
        ['Total Internal Transactions', str(data['summary']['total_internal']), f"${data['summary']['internal_amount']:,.2f}"],
        ['Total Bank Transactions', str(data['summary']['total_bank']), f"${data['summary']['bank_amount']:,.2f}"],
        ['Matched Transactions', str(data['summary']['matched_count']), f"${data['summary']['matched_amount']:,.2f}"],
        ['Unmatched Internal', str(data['summary']['unmatched_internal']), f"${data['summary']['unmatched_internal_amount']:,.2f}"],
        ['Unmatched Bank', str(data['summary']['unmatched_bank']), f"${data['summary']['unmatched_bank_amount']:,.2f}"]
    ]
    
    summary_table = Table(summary_data)
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    content.append(summary_table)
    content.append(Spacer(1, 20))
    
    # Exception reasons section
    content.append(Paragraph("Top Exception Reasons", heading_style))
    
    if data['reasons']:
        reasons_data = [['Reason', 'Count']]
        for reason, count in data['reasons'][:5]:  # Top 5
            reasons_data.append([reason, str(count)])
        
        reasons_table = Table(reasons_data)
        reasons_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        content.append(reasons_table)
    else:
        content.append(Paragraph("No exception reasons found.", styles['Normal']))
    
    content.append(Spacer(1, 30))
    
    # Interactive link to detailed dashboard
    dashboard_url = f"http://127.0.0.1:5000/ui/report-details?run_id={run_id}"
    link_text = f'<link href="{dashboard_url}"><u>Open detailed dashboard</u></link>'
    content.append(Paragraph(link_text, styles['Normal']))
    
    # Build PDF
    doc.build(content)
    logging.info(f"Generated PDF report: {file_path}")
    
    return file_path

def _generate_xlsx_report(run_id: str, timestamp: str) -> str:
    """Generate XLSX report using pandas and XlsxWriter"""
    filename = f"reconciliation_report_{timestamp}.xlsx"
    file_path = os.path.join(Config.REPORT_DIR, filename)
    
    # Get report data
    data = _get_report_data()
    
    with pd.ExcelWriter(file_path, engine='xlsxwriter') as writer:
        # Summary sheet
        summary_data = {
            'Metric': [
                'Total Internal Transactions',
                'Total Bank Transactions', 
                'Matched Transactions',
                'Unmatched Internal',
                'Unmatched Bank'
            ],
            'Count': [
                data['summary']['total_internal'],
                data['summary']['total_bank'],
                data['summary']['matched_count'],
                data['summary']['unmatched_internal'],
                data['summary']['unmatched_bank']
            ],
            'Amount': [
                data['summary']['internal_amount'],
                data['summary']['bank_amount'],
                data['summary']['matched_amount'],
                data['summary']['unmatched_internal_amount'],
                data['summary']['unmatched_bank_amount']
            ]
        }
        
        summary_df = pd.DataFrame(summary_data)
        summary_df.to_excel(writer, sheet_name='Summary', index=False)
        
        # Internal transactions sheet
        if data['transactions']['internal']:
            internal_df = pd.DataFrame(data['transactions']['internal'])
            internal_df.to_excel(writer, sheet_name='Internal Transactions', index=False)
        
        # Bank transactions sheet
        if data['transactions']['bank']:
            bank_df = pd.DataFrame(data['transactions']['bank'])
            bank_df.to_excel(writer, sheet_name='Bank Transactions', index=False)
        
        # Matches sheet
        if data['matches']:
            matches_df = pd.DataFrame(data['matches'])
            matches_df.to_excel(writer, sheet_name='Matches', index=False)
        
        # Format the workbook
        workbook = writer.book
        
        # Add formats
        money_format = workbook.add_format({'num_format': '$#,##0.00'})
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#D7E4BC',
            'border': 1
        })
        
        # Apply formatting to summary sheet
        summary_worksheet = writer.sheets['Summary']
        summary_worksheet.set_column('C:C', 15, money_format)
        
        # Format headers
        for col_num, value in enumerate(summary_df.columns.values):
            summary_worksheet.write(0, col_num, value, header_format)
    
    logging.info(f"Generated XLSX report: {file_path}")
    return file_path

def _get_report_data() -> Dict[str, Any]:
    """Get data for report generation"""
    db = get_db()
    
    # Get collections
    transactions = db.transactions_s
    matches = db.matches_s
    
    # Summary data
    total_internal = transactions.count_documents({'type': 'internal'})
    total_bank = transactions.count_documents({'type': 'bank'})
    matched_count = matches.count_documents({'status': {'$in': ['auto', 'confirmed']}})
    
    # Amount aggregations
    internal_amount_pipeline = [
        {'$match': {'type': 'internal'}},
        {'$group': {'_id': None, 'total': {'$sum': '$amount'}}}
    ]
    internal_amount_result = list(transactions.aggregate(internal_amount_pipeline))
    internal_amount = internal_amount_result[0]['total'] if internal_amount_result else 0
    
    bank_amount_pipeline = [
        {'$match': {'type': 'bank'}},
        {'$group': {'_id': None, 'total': {'$sum': '$amount'}}}
    ]
    bank_amount_result = list(transactions.aggregate(bank_amount_pipeline))
    bank_amount = bank_amount_result[0]['total'] if bank_amount_result else 0
    
    # Matched amount (from internal transactions)
    matched_internal_ids = [match['internal_id'] for match in matches.find({'status': {'$in': ['auto', 'confirmed']}}, {'internal_id': 1})]
    matched_amount_pipeline = [
        {'$match': {'_id': {'$in': matched_internal_ids}}},
        {'$group': {'_id': None, 'total': {'$sum': '$amount'}}}
    ]
    matched_amount_result = list(transactions.aggregate(matched_amount_pipeline))
    matched_amount = matched_amount_result[0]['total'] if matched_amount_result else 0
    
    # Unmatched amounts
    unmatched_internal_amount = internal_amount - matched_amount
    
    matched_bank_ids = [match['bank_id'] for match in matches.find({'status': {'$in': ['auto', 'confirmed']}}, {'bank_id': 1})]
    unmatched_bank_amount_pipeline = [
        {'$match': {'type': 'bank', '_id': {'$nin': matched_bank_ids}}},
        {'$group': {'_id': None, 'total': {'$sum': '$amount'}}}
    ]
    unmatched_bank_amount_result = list(transactions.aggregate(unmatched_bank_amount_pipeline))
    unmatched_bank_amount = unmatched_bank_amount_result[0]['total'] if unmatched_bank_amount_result else 0
    
    # Reason codes frequency
    reason_pipeline = [
        {'$unwind': '$reason_codes'},
        {'$group': {'_id': '$reason_codes', 'count': {'$sum': 1}}},
        {'$sort': {'count': -1}}
    ]
    reason_results = list(matches.aggregate(reason_pipeline))
    reasons = [(r['_id'], r['count']) for r in reason_results]
    
    # Transaction data for XLSX
    internal_transactions = list(transactions.find({'type': 'internal'}, {'_id': 0}))
    bank_transactions = list(transactions.find({'type': 'bank'}, {'_id': 0}))
    
    # Match data with joined information
    match_pipeline = [
        {'$lookup': {
            'from': 'transactions',
            'localField': 'internal_id',
            'foreignField': '_id',
            'as': 'internal_tx'
        }},
        {'$lookup': {
            'from': 'transactions',
            'localField': 'bank_id',
            'foreignField': '_id',
            'as': 'bank_tx'
        }},
        {'$unwind': '$internal_tx'},
        {'$unwind': '$bank_tx'},
        {'$project': {
            'status': 1,
            'score': 1,
            'reason_codes': 1,
            'created_at': 1,
            'internal_date': '$internal_tx.date',
            'internal_amount': '$internal_tx.amount',
            'internal_reference': '$internal_tx.reference',
            'bank_date': '$bank_tx.date',
            'bank_amount': '$bank_tx.amount',
            'bank_reference': '$bank_tx.reference'
        }}
    ]
    match_data = list(matches.aggregate(match_pipeline))
    
    return {
        'summary': {
            'total_internal': total_internal,
            'total_bank': total_bank,
            'matched_count': matched_count,
            'unmatched_internal': total_internal - matched_count,
            'unmatched_bank': total_bank - matched_count,
            'internal_amount': internal_amount,
            'bank_amount': bank_amount,
            'matched_amount': matched_amount,
            'unmatched_internal_amount': unmatched_internal_amount,
            'unmatched_bank_amount': unmatched_bank_amount
        },
        'reasons': reasons,
        'transactions': {
            'internal': internal_transactions,
            'bank': bank_transactions
        },
        'matches': match_data
    }
