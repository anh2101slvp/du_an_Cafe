# -*- coding: utf-8 -*-
{
    'name': 'Web App Nhân sự Cà phê (/cafe-hr)',
    'version': '17.0.2.0.0',
    'category': 'Human Resources',
    'summary': 'Ứng dụng web đầy đủ chức năng CRUD kết nối cả 4 module con',
    'author': 'Nhóm BTL Mã nguồn mở',
    'depends': [
        'cafe_hr_base',
        'cafe_hr_branch',
        'cafe_hr_availability',
        'cafe_hr_shift',
        'cafe_hr_payslip',
    ],
    'data': [
        'views/web_template.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}