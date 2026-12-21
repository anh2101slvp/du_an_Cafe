{
    'name': 'Cafe HR Bridge (Liên thông TV1 - TV2 - TV3 - TV4)',
    'version': '17.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Liên thông dữ liệu Lịch rảnh -> Xếp ca -> Phiếu lương cho CafeHR',
    'author': 'Nhom 16 - IT6030',
    'license': 'LGPL-3',
    'depends': [
        'cafe_hr_base',
        'cafe_hr_branch',
        'cafe_hr_availability',
        'cafe_hr_shift',
        'cafe_hr_payslip',
    ],
    'data': [
        'views/availability_bridge_views.xml',
        'views/shift_bridge_views.xml',
        'views/payslip_bridge_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}