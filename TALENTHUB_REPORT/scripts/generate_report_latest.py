# -*- coding: utf-8 -*-
"""Generate the current TalentHub graduation report from the faculty template and SRS."""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SRS_PATH = Path(r"D:\CDTN2\Tailieu\SRS_28_da_dien.xlsx")
TEMPLATE_PATH = Path.home() / "Downloads" / "Chuyên đề tốt nghiệp 2-Mẫu báo cáo (2).docx"
OUT_PATH = ROOT / "Bao_Cao_Chuyen_De_Tot_Nghiep_2_TalentHub.docx"
DIAGRAM_DIR = ROOT / "diagram_exports"

TITLE = "XÂY DỰNG NỀN TẢNG TUYỂN DỤNG TRỰC TUYẾN TALENTHUB"
ADVISOR = "ThS. Nguyễn Văn Trung"
STUDENTS = [
    ("Nguyễn Phạm Quang Thiện", "2374802011250"),
    ("Nguyễn Ái Băng Nhi", "2374802010368"),
    ("Nguyễn Hoàng Cẩm Trúc", "2374802010526"),
]

SCREENSHOTS = [
    ("H01", "Trang chủ", "Khách", "/"),
    ("H02", "Đăng ký", "Khách", "/dang-ky"),
    ("H03", "Đăng nhập", "Sinh viên", "/dang-nhap"),
    ("H04", "Danh sách việc làm", "Khách/Sinh viên", "/viec-lam?keyword="),
    ("H05", "Chi tiết tin tuyển dụng", "Sinh viên", "/viec-lam/[slug]"),
    ("H06", "Chọn CV để ứng tuyển", "Sinh viên", "Panel ứng tuyển trên trang chi tiết tin"),
    ("H07", "Quản lý CV", "Sinh viên", "/sinh-vien/cv"),
    ("H08", "Xem trước CV đã tải lên", "Sinh viên", "/sinh-vien/cv/[cvId]/xem"),
    ("H09", "Phân tích CV bằng AI", "Sinh viên", "/sinh-vien/cv/[cvId]?jobId="),
    ("H10", "Hồ sơ ứng viên", "Sinh viên", "/sinh-vien/ho-so"),
    ("H11", "Các đơn ứng tuyển", "Sinh viên", "/sinh-vien/ung-tuyen"),
    ("H12", "Việc làm đã lưu", "Sinh viên", "/sinh-vien/viec-da-luu"),
    ("H13", "Tin nhắn thời gian thực", "Sinh viên/Nhà tuyển dụng", "/tin-nhan"),
    ("H14", "Thông báo trong ứng dụng", "Sinh viên", "Biểu tượng chuông trên thanh điều hướng"),
    ("H15", "Hồ sơ công ty", "Nhà tuyển dụng", "/cong-ty/ho-so"),
    ("H16", "Quản lý tin tuyển dụng", "Nhà tuyển dụng", "/cong-ty/tin-tuyen-dung"),
    ("H17", "Tạo tin tuyển dụng", "Nhà tuyển dụng", "/cong-ty/tin-tuyen-dung/tao"),
    ("H18", "Đăng tin và chọn gói", "Nhà tuyển dụng", "/cong-ty/tin-tuyen-dung/[jobId]/dang-tin"),
    ("H19", "Ví công ty", "Nhà tuyển dụng", "/cong-ty/vi-tien"),
    ("H20", "Kết quả thanh toán VNPAY", "Nhà tuyển dụng", "/thanh-toan/ket-qua"),
    ("H21", "Danh sách ứng viên và CV", "Nhà tuyển dụng", "Danh sách hồ sơ trong tin của công ty"),
    ("H22", "Duyệt tin tuyển dụng", "STAFF", "/staff/tin-cho-duyet"),
    ("H23", "Xác minh doanh nghiệp", "STAFF", "/staff/cong-ty-xac-minh"),
    ("H24", "Quản lý tài khoản", "SUPER_ADMIN", "/admin/tai-khoan"),
    ("H25", "Quản lý bảng giá", "SUPER_ADMIN", "/admin/bang-gia"),
    ("H26", "Swagger API", "Kỹ thuật", "/api/docs"),
]

FIGURES = [
    ("3.1", "Sơ đồ Use Case tổng quát", "use_case_overall.png"),
    ("3.2", "Hoạt động ứng viên nộp hồ sơ", "activity_job_application.png"),
    ("3.3", "Hoạt động nhà tuyển dụng đăng tin", "activity_job_posting.png"),
    ("4.1", "Use Case của ứng viên", "use_case_candidate.png"),
    ("4.2", "Use Case của nhà tuyển dụng", "use_case_employer.png"),
    ("4.3", "Use Case quản trị và vận hành", "use_case_admin.png"),
    ("4.4", "Kiến trúc triển khai TalentHub", "system_architecture.png"),
    ("4.5", "Sequence xác thực", "sequence_authentication.png"),
    ("4.6", "Sequence ứng tuyển", "sequence_application.png"),
    ("4.7", "Sequence thanh toán VNPAY", "sequence_payment.png"),
    ("4.8", "Sequence nhắn tin", "sequence_messaging.png"),
]


_SRS_WORKBOOK = None
REPORT_BODY_ENABLED = False
CURRENT_HEADING = ""
TABLE_CAPTIONS: list[str] = []
TABLE_LIST_PARAGRAPH = None


def srs_rows(sheet_name: str, min_row: int = 4) -> list[list[str]]:
    global _SRS_WORKBOOK
    if _SRS_WORKBOOK is None:
        _SRS_WORKBOOK = load_workbook(SRS_PATH, data_only=True, read_only=True)
    sheet = _SRS_WORKBOOK[sheet_name]
    rows = []
    for row in sheet.iter_rows(min_row=min_row, values_only=True):
        values = ["" if value is None else str(value).strip() for value in row]
        if any(values):
            rows.append(values)
    return rows


def set_cell_shading(cell, fill: str) -> None:
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    cell._tc.get_or_add_tcPr().append(shading)


def set_repeat_table_header(row) -> None:
    row_props = row._tr.get_or_add_trPr()
    repeat = OxmlElement("w:tblHeader")
    repeat.set(qn("w:val"), "true")
    row_props.append(repeat)


def prevent_row_split(row) -> None:
    row_props = row._tr.get_or_add_trPr()
    row_props.append(OxmlElement("w:cantSplit"))


def set_run_font(run, size: float = 13, bold: bool | None = None, italic: bool | None = None) -> None:
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def add_page_field(paragraph) -> None:
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    current = OxmlElement("w:t")
    current.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run = paragraph.add_run()
    run._r.append(begin)
    run._r.append(instruction)
    run._r.append(separate)
    run._r.append(current)
    run._r.append(end)
    set_run_font(run, 10)


def configure_page_number(section, format_name: str | None, start: int | None = None) -> None:
    section.header.is_linked_to_previous = False
    header = section.header
    for paragraph in header.paragraphs:
        paragraph.clear()
    paragraph = header.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(0)
    add_page_field(paragraph)
    if format_name or start is not None:
        section_properties = section._sectPr
        page_number = section_properties.find(qn("w:pgNumType"))
        if page_number is None:
            page_number = OxmlElement("w:pgNumType")
            section_properties.append(page_number)
        if format_name:
            page_number.set(qn("w:fmt"), format_name)
        if start is not None:
            page_number.set(qn("w:start"), str(start))


def clear_template_body(doc: Document) -> None:
    body = doc._element.body
    for child in list(body):
        if child.tag != qn("w:sectPr"):
            body.remove(child)


def style_document(doc: Document) -> None:
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(3)
    section.right_margin = Cm(2)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    normal.font.size = Pt(13)
    normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.first_line_indent = Cm(1)
    for style_name, size in (("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 13)):
        style = doc.styles[style_name]
        style.font.name = "Times New Roman"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.space_before = Pt(10)
        style.paragraph_format.space_after = Pt(4)


def add_para(
    doc: Document,
    text: str,
    *,
    bold: bool = False,
    italic: bool = False,
    indent: bool = True,
    align=None,
    size: float = 13,
    keep_with_next: bool = False,
):
    paragraph = doc.add_paragraph()
    paragraph.alignment = align or WD_ALIGN_PARAGRAPH.JUSTIFY
    paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    paragraph.paragraph_format.first_line_indent = Cm(1) if indent else Cm(0)
    paragraph.paragraph_format.space_after = Pt(3)
    paragraph.paragraph_format.keep_with_next = keep_with_next
    run = paragraph.add_run(text)
    set_run_font(run, size=size, bold=bold, italic=italic)
    return paragraph


def add_heading(doc: Document, text: str, level: int = 1):
    global CURRENT_HEADING
    paragraph = doc.add_paragraph(style=f"Heading {level}")
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = paragraph.add_run(text)
    set_run_font(run, size={1: 16, 2: 14, 3: 13}[level], bold=True)
    if REPORT_BODY_ENABLED:
        CURRENT_HEADING = text
    return paragraph


def add_bullet(doc: Document, text: str, numbered: bool = False) -> None:
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(1)
    paragraph.paragraph_format.first_line_indent = Cm(-0.5)
    paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    run = paragraph.add_run(f"- {text}")
    set_run_font(run)


def add_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    font_size: float = 9,
    caption: str | None = None,
):
    if REPORT_BODY_ENABLED:
        title = caption or CURRENT_HEADING or "Bảng dữ liệu"
        caption_text = f"Bảng {len(TABLE_CAPTIONS) + 1}. {title}"
        add_caption(doc, caption_text)
        TABLE_CAPTIONS.append(caption_text)
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.autofit = True
    header = table.rows[0]
    set_repeat_table_header(header)
    prevent_row_split(header)
    for index, value in enumerate(headers):
        cell = header.cells[index]
        cell.text = ""
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_shading(cell, "D9EAF7")
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.space_after = Pt(0)
        run = paragraph.add_run(value)
        set_run_font(run, size=font_size, bold=True)
    for values in rows:
        row = table.add_row()
        prevent_row_split(row)
        for index, value in enumerate(values):
            cell = row.cells[index]
            cell.text = ""
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            paragraph = cell.paragraphs[0]
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            paragraph.paragraph_format.first_line_indent = Cm(0)
            paragraph.paragraph_format.line_spacing = 1.0
            paragraph.paragraph_format.space_after = Pt(0)
            run = paragraph.add_run(str(value))
            set_run_font(run, size=font_size)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return table


def add_caption(doc: Document, text: str, *, figure: bool = False) -> None:
    add_para(
        doc,
        text,
        bold=True,
        indent=False,
        align=WD_ALIGN_PARAGRAPH.CENTER if figure else WD_ALIGN_PARAGRAPH.LEFT,
        size=12,
        keep_with_next=figure,
    )


def add_figure(doc: Document, number: str, caption: str, filename: str) -> None:
    path = DIAGRAM_DIR / filename
    if path.exists():
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.add_run().add_picture(str(path), width=Cm(15))
    else:
        add_para(doc, f"[VỊ TRÍ CHÈN HÌNH {number}: xuất sơ đồ {filename} từ thư mục diagrams/]", bold=True, indent=False)
    add_caption(doc, f"Hình {number}. {caption}", figure=True)
    add_para(doc, "Nguồn: Nhóm thực hiện, đối chiếu sơ đồ và mã nguồn TalentHub.", indent=False, size=10)


def add_field(paragraph, instruction: str) -> None:
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    code = OxmlElement("w:instrText")
    code.set(qn("xml:space"), "preserve")
    code.text = f" {instruction} "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "Mở Word và cập nhật trường để hiển thị."
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run = paragraph.add_run()
    run._r.extend([begin, code, separate, placeholder, end])
    set_run_font(run, 11)


def add_cover(doc: Document, srs_meta: list[str]) -> None:
    names = "\n".join(f"{name.upper()} - {student_id}" for name, student_id in STUDENTS)
    for cover_index in range(2):
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_before = Pt(25)
        paragraph.paragraph_format.first_line_indent = Cm(0)
        run = paragraph.add_run(
            "TRƯỜNG ĐẠI HỌC VĂN LANG\n"
            "KHOA CÔNG NGHỆ THÔNG TIN\n\n\n"
            "CHUYÊN ĐỀ TỐT NGHIỆP 2\n"
            "NGÀNH: CÔNG NGHỆ THÔNG TIN (7480201)\n"
            "Chuyên ngành: Công nghệ phần mềm\n\n\n"
            f"{TITLE}\n\n\n"
            "SINH VIÊN THỰC HIỆN:\n"
            f"{names}\n\n"
            f"GIẢNG VIÊN HƯỚNG DẪN: {ADVISOR}\n\n\n"
            "TP. HỒ CHÍ MINH – 2026"
        )
        set_run_font(run, size=14, bold=True)
        if cover_index == 0:
            doc.add_page_break()


def add_preliminary(doc: Document, ref_meta: list[str]) -> None:
    global TABLE_LIST_PARAGRAPH
    add_heading(doc, "LỜI CẢM ƠN", 1)
    add_para(
        doc,
        "Nhóm xin chân thành cảm ơn ThS. Nguyễn Văn Trung, giảng viên hướng dẫn, đã dành thời gian "
        "định hướng, góp ý và hỗ trợ nhóm trong quá trình xác định phạm vi, phân tích yêu cầu và hoàn "
        "thiện sản phẩm TalentHub. Nhóm xin cảm ơn Khoa Công nghệ Thông tin, Trường Đại học Văn Lang "
        "cùng các thầy cô đã trang bị kiến thức nền tảng về phân tích thiết kế hệ thống, cơ sở dữ liệu "
        "và phát triển phần mềm. Nhóm cũng trân trọng cảm ơn các thành viên đã phối hợp trong việc xây "
        "dựng mã nguồn, kiểm thử và chuẩn bị tài liệu. Những thiếu sót còn lại trong báo cáo là trách "
        "nhiệm của nhóm và sẽ được tiếp tục chỉnh sửa theo góp ý của giảng viên."
    )
    add_para(doc, "TP. Hồ Chí Minh, ngày …… tháng …… năm 2026", align=WD_ALIGN_PARAGRAPH.RIGHT, indent=False)
    add_para(doc, "ĐẠI DIỆN NHÓM", bold=True, align=WD_ALIGN_PARAGRAPH.RIGHT, indent=False)
    add_para(doc, "(Ký tên và ghi rõ họ tên)", italic=True, align=WD_ALIGN_PARAGRAPH.RIGHT, indent=False)
    doc.add_page_break()

    add_heading(doc, "LỜI CAM ĐOAN", 1)
    add_para(
        doc,
        "Chúng em cam đoan báo cáo này được thực hiện trong khuôn khổ học phần Chuyên đề tốt nghiệp 2 "
        "dưới sự hướng dẫn của giảng viên. Nội dung mô tả hệ thống được đối chiếu với mã nguồn TalentHub "
        "và SRS phiên bản 1.0 cập nhật ngày 27/11/2026. Các số liệu về trạng thái kiểm thử được ghi rõ "
        "nguồn và mức độ có thể kiểm chứng; nhóm không xem một chức năng tồn tại trong mã nguồn là bằng "
        "chứng thay thế cho kết quả chạy kiểm thử. Tài liệu, công nghệ và nguồn tham khảo của bên thứ ba "
        "được liệt kê trong phần Tài liệu tham khảo. Nhóm chịu trách nhiệm về tính trung thực của nội "
        "dung và sẽ bổ sung chữ ký, ngày xác nhận trước khi nộp bản chính thức."
    )
    add_para(doc, "TP. Hồ Chí Minh, ngày …… tháng …… năm 2026", align=WD_ALIGN_PARAGRAPH.RIGHT, indent=False)
    add_para(doc, "ĐẠI DIỆN NHÓM", bold=True, align=WD_ALIGN_PARAGRAPH.RIGHT, indent=False)
    add_para(doc, "(Ký tên và ghi rõ họ tên)", italic=True, align=WD_ALIGN_PARAGRAPH.RIGHT, indent=False)
    doc.add_page_break()

    add_heading(doc, "TÓM TẮT", 1)
    add_para(
        doc,
        "Đề tài xây dựng TalentHub, một nền tảng web tuyển dụng tập trung kết nối sinh viên tìm việc "
        "với doanh nghiệp. Bài toán xuất phát từ việc thông tin tuyển dụng, CV, hồ sơ ứng tuyển và trao "
        "đổi thường bị phân tán trên nhiều kênh, khiến ứng viên khó theo dõi tiến độ còn nhà tuyển dụng "
        "thiếu một quy trình nhất quán để đăng tin, tiếp nhận và sàng lọc hồ sơ. Hệ thống hướng đến số "
        "hóa vòng đời tuyển dụng từ tạo tin, kiểm duyệt, tìm kiếm đến nộp và xử lý đơn ứng tuyển."
    )
    add_para(
        doc,
        "Nhóm sử dụng phương pháp phân tích tài liệu SRS, khảo sát cấu trúc mã nguồn hiện tại, mô hình "
        "hóa actor/use case/trạng thái và kiểm tra đối chiếu giữa yêu cầu với route giao diện, API và "
        "schema dữ liệu. Kiến trúc triển khai tách frontend Next.js 15 và backend NestJS 11 theo "
        "monorepo npm; API REST được version hóa dưới /api/v1. MySQL 8 được truy cập qua Prisma ORM. "
        "Hệ thống có bốn vai trò được xác thực: STUDENT, COMPANY, STAFF và SUPER_ADMIN; khách chưa "
        "đăng nhập chỉ sử dụng các chức năng công khai."
    )
    add_para(
        doc,
        "Các chức năng đã được hiện thực trong mã nguồn gồm quản lý hồ sơ sinh viên/công ty, tìm và "
        "lọc tin, lưu tin, tạo CV bằng builder hoặc tải tệp, xuất PDF, ứng tuyển và theo dõi trạng thái, "
        "quản lý tin và ứng viên, kiểm duyệt tin/doanh nghiệp, báo cáo, đánh giá, thông báo, chat "
        "Socket.IO, phân tích CV bằng Gemini, ví công ty và thanh toán VNPAY Sandbox. Tệp được lưu qua "
        "Cloudinary; quyền truy cập CV và tệp chat được kiểm tra ở API. Theo SRS, ứng dụng web có 35 "
        "trang, API có 23 controller và schema có 38 model."
    )
    add_para(
        doc,
        "Kết quả kiểm thử được trình bày theo nguồn: SRS ghi nhận 83 trường hợp trên poster, trong đó "
        "79 đạt và 4 chưa đạt/chưa thống nhất; workbook 121 test case trong repository chưa có kết quả "
        "thực thi. Vì vậy, báo cáo không xem 79/83 là kết quả được tái chạy độc lập. Các hạn chế cần "
        "theo dõi gồm lỗi tìm kiếm/gợi ý được ghi nhận, sai khác mong đợi bcrypt so với argon2 thực tế, "
        "độ đáp ứng trên thiết bị di động, phạm vi E2E còn thiếu, VNPAY vẫn ở Sandbox và các tích hợp "
        "AI/email/lưu trữ phụ thuộc cấu hình dịch vụ [1][6]."
    )
    add_para(doc, "Từ khóa: TalentHub; tuyển dụng trực tuyến; Next.js; NestJS; Prisma; MySQL.", bold=True, indent=False)
    doc.add_page_break()

    add_heading(doc, "ABSTRACT", 1)
    add_para(
        doc,
        "This report presents TalentHub, a web-based recruitment platform that connects student "
        "candidates with employers. The project addresses the fragmentation of job postings, resumes, "
        "applications, and communication across separate channels. The system digitizes the recruitment "
        "workflow from job creation and moderation to job discovery, application submission, and "
        "candidate review. The analysis combines the project SRS, source-code inspection, use-case and "
        "state modeling, and traceability checks across the web routes, API modules, and database schema."
    )
    add_para(
        doc,
        "TalentHub is implemented as an npm monorepo with a Next.js 15 frontend and a NestJS 11 REST "
        "API under /api/v1. MySQL 8 is accessed through Prisma ORM. Authenticated roles are STUDENT, "
        "COMPANY, STAFF, and SUPER_ADMIN, while guests can use public recruitment pages. Implemented "
        "features include student and company profiles, job search, saved jobs, CV builder and upload, "
        "PDF export, applications and status tracking, employer candidate management, staff moderation, "
        "in-app notifications, Socket.IO messaging, Gemini-based CV analysis, company wallet, and VNPAY "
        "Sandbox payments. Cloudinary is used for media storage, with server-side authorization for "
        "private CV and chat files."
    )
    add_para(
        doc,
        "The SRS reports 35 web pages, 23 API controllers, and 38 Prisma models. Testing results are "
        "reported with explicit provenance: the SRS records 79 passing cases out of 83 poster cases, "
        "with four unresolved or mismatched cases, whereas the repository workbook contains 121 test "
        "cases with execution fields left blank. The poster result was not independently reproduced "
        "for this report. Outstanding concerns include job-search cases, a bcrypt-versus-Argon2 test "
        "expectation mismatch, mobile responsiveness, incomplete end-to-end coverage, Sandbox-only "
        "payment, and external-service configuration dependencies."
    )
    add_para(doc, "Keywords: TalentHub; online recruitment; Next.js; NestJS; Prisma; MySQL.", bold=True, indent=False)
    doc.add_page_break()

    add_heading(doc, "MỤC LỤC", 1)
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Cm(0)
    add_field(paragraph, 'TOC \\o "1-3" \\h \\z \\u')
    add_para(doc, "Trong Microsoft Word, chọn toàn bộ tài liệu và nhấn F9 để cập nhật mục lục, số trang và trường tự động.", italic=True, indent=False, size=10)
    doc.add_page_break()

    add_heading(doc, "DANH MỤC HÌNH VẼ", 1)
    figure_rows = [[f"Hình {number}", caption] for number, caption, _ in FIGURES]
    figure_rows.extend([[f"Hình 4.{10 + index}", f"Giao diện minh họa {title} ({screenshot_id})"] for index, (screenshot_id, title, _, _) in enumerate(SCREENSHOTS)])
    figure_rows.append(["Hình 4.36", "Mô hình dữ liệu ERD trích từ schema.prisma"])
    add_table(doc, ["Ký hiệu", "Tên hình"], figure_rows, font_size=10)
    doc.add_page_break()

    add_heading(doc, "DANH MỤC BẢNG", 1)
    TABLE_LIST_PARAGRAPH = doc.add_paragraph()
    TABLE_LIST_PARAGRAPH.paragraph_format.first_line_indent = Cm(0)
    doc.add_page_break()

    add_heading(doc, "DANH MỤC TỪ VIẾT TẮT", 1)
    abbreviations = [
        ["AI", "Artificial Intelligence – Trí tuệ nhân tạo"],
        ["API", "Application Programming Interface – Giao diện lập trình ứng dụng"],
        ["CV", "Curriculum Vitae – Hồ sơ ứng viên"],
        ["CRUD", "Create, Read, Update, Delete – Tạo, đọc, cập nhật, xóa"],
        ["DTO", "Data Transfer Object – Đối tượng truyền dữ liệu"],
        ["E2E", "End-to-End – Kiểm thử xuyên suốt"],
        ["FR", "Functional Requirement – Yêu cầu chức năng"],
        ["HTTP/HTTPS", "Hypertext Transfer Protocol / Secure"],
        ["IPN", "Instant Payment Notification – Thông báo thanh toán"],
        ["JWT", "JSON Web Token"],
        ["NFR", "Non-Functional Requirement – Yêu cầu phi chức năng"],
        ["ORM", "Object-Relational Mapping"],
        ["RBAC", "Role-Based Access Control – Phân quyền theo vai trò"],
        ["REST", "Representational State Transfer"],
        ["SRS", "Software Requirements Specification – Đặc tả yêu cầu phần mềm"],
        ["UC", "Use Case – Ca sử dụng"],
        ["UI", "User Interface – Giao diện người dùng"],
        ["VNPAY", "Cổng thanh toán điện tử VNPAY"],
        ["WebSocket", "Giao thức kết nối hai chiều thời gian thực"],
    ]
    add_table(doc, ["Từ viết tắt", "Diễn giải"], abbreviations, font_size=10)


def chapter_1(doc: Document, srs_meta: list[str]) -> None:
    add_heading(doc, "CHƯƠNG 1: MỞ ĐẦU", 1)
    add_heading(doc, "1.1. Lý do chọn đề tài", 2)
    add_para(
        doc,
        "Quá trình tìm việc và tuyển dụng thường cần nhiều loại thông tin khác nhau: mô tả vị trí, "
        "thông tin doanh nghiệp, CV, hồ sơ ứng tuyển và lịch sử trao đổi. Khi các dữ liệu này nằm rời "
        "rạc trong nhóm mạng xã hội, email hoặc tệp cá nhân, ứng viên khó biết hồ sơ đang ở bước nào; "
        "nhà tuyển dụng phải tổng hợp thông tin thủ công và khó duy trì quy trình đánh giá thống nhất. "
        "Sinh viên là nhóm có nhu cầu hoàn thiện CV, tìm cơ hội phù hợp và nhận phản hồi rõ ràng, trong "
        "khi doanh nghiệp cần công cụ đăng tin và quản lý ứng viên tập trung."
    )
    add_para(
        doc,
        "SRS TalentHub đặt mục tiêu tập hợp các bước chính vào một nền tảng: tài khoản và hồ sơ, đăng "
        "tin có kiểm duyệt, tìm kiếm, CV, ứng tuyển, trao đổi và thanh toán phí đăng tin. Đề tài có "
        "giá trị thực hành ở việc tích hợp frontend, API, dữ liệu quan hệ và các dịch vụ bên ngoài "
        "trong một quy trình có phân quyền, đồng thời tạo điều kiện để nhóm vận dụng kiến thức phân "
        "tích yêu cầu, thiết kế phần mềm, kiểm thử và triển khai [1][2][3]."
    )

    add_heading(doc, "1.2. Mục tiêu đề tài", 2)
    add_para(doc,     "Mục tiêu tổng quát: xây dựng và mô tả một nền tảng web tuyển dụng có thể hỗ trợ các bên theo dõi quy trình từ tin tuyển dụng đến hồ sơ ứng viên [1].", bold=True)
    for item in [
        "Chuẩn hóa yêu cầu theo tác nhân, ưu tiên, use case, quy tắc nghiệp vụ và tiêu chí nghiệm thu.",
        "Xây dựng web cho khách, sinh viên, nhà tuyển dụng, nhân viên vận hành và quản trị hệ thống.",
        "Tổ chức API theo miền nghiệp vụ; bảo vệ thao tác bằng JWT và RBAC; kiểm tra dữ liệu đầu vào.",
        "Quản lý dữ liệu tuyển dụng, CV, thanh toán, chat và kiểm duyệt trong MySQL/Prisma.",
        "Tích hợp Cloudinary, SMTP, Google Gemini, Socket.IO và VNPAY Sandbox theo cấu hình môi trường.",
        "Đối chiếu kết quả hiện thực với SRS và nêu rõ các hạng mục chưa kiểm thử hoặc còn giới hạn.",
    ]:
        add_bullet(doc, item)

    add_heading(doc, "1.3. Đối tượng, phạm vi và giới hạn", 2)
    add_para(
        doc,
        "Đối tượng nghiên cứu là quy trình tuyển dụng trực tuyến và các thành phần phần mềm phục vụ "
        "quy trình đó. Phạm vi hiện thực là ứng dụng web TalentHub gồm `apps/web`, `apps/api` và "
        "schema Prisma trong repository. Phạm vi không bao gồm ứng dụng native cho Android/iOS, hệ "
        "thống payroll, quản lý chấm công hoặc một sàn freelance có đầy đủ vòng đời giao việc."
    )
    add_table(
        doc,
        ["Hạng mục", "Đề cương/ý tưởng ban đầu", "Sản phẩm đối chiếu mã nguồn"],
        [
            ["Nghiệp vụ", "Việc làm thêm/freelance, có thể theo dạng gig", "Nền tảng tuyển dụng; `EmploymentType` hiện chỉ có `FULL_TIME`"],
            ["Backend", "Spring Boot", "NestJS 11, TypeScript, REST `/api/v1`"],
            ["Frontend", "React", "Next.js 15, React, TypeScript, Tailwind"],
            ["Thanh toán", "Ngoài phạm vi hoặc hướng mở rộng", "Ví công ty và VNPAY Sandbox; chưa phải xử lý tiền thật production"],
            ["Chat", "Hướng phát triển", "Socket.IO namespace `/chat` đã có trong kiến trúc/code"],
            ["AI", "Không nêu trong phạm vi ban đầu", "Gemini cho hỗ trợ CV/job-match khi có API key"],
        ],
        font_size=9,
    )
    add_para(
        doc,
        "Lưu ý phân biệt: schema còn có `WorkScheduleType.PART_TIME` cho lịch làm việc/khả năng sẵn sàng; "
        "điều này không đồng nghĩa `EmploymentType` đã hỗ trợ hợp đồng việc làm part-time. Báo cáo "
        "không diễn giải lịch rảnh của sinh viên thành tính năng marketplace gig."
    )

    add_heading(doc, "1.4. Câu hỏi và giả thuyết nghiên cứu", 2)
    add_para(doc, "Câu hỏi nghiên cứu: (1) làm thế nào để quản lý tập trung vòng đời tin và hồ sơ; (2) làm thế nào để kiểm soát quyền giữa bốn vai trò; (3) làm thế nào để tích hợp CV, thanh toán và chat mà vẫn kiểm tra quyền truy cập; (4) mức độ hiện thực có thể truy vết đến SRS ra sao?")
    add_para(doc, "Giả thuyết thực hiện: nếu nghiệp vụ được chia thành các module API, dữ liệu có ràng buộc và các trạng thái được kiểm soát, hệ thống có thể giảm thao tác rời rạc và minh bạch hóa bước xử lý. Giả thuyết này cần được đánh giá thêm bằng kiểm thử và phản hồi người dùng; báo cáo hiện không khẳng định hiệu quả định lượng khi chưa có khảo sát hoặc dữ liệu vận hành.")

    add_heading(doc, "1.5. Phương pháp nghiên cứu", 2)
    for item in [
        "Nghiên cứu tài liệu: đọc SRS phiên bản 1.0, README và tài liệu triển khai/bảo mật của repository [1][4][5].",
        "Phân tích hệ thống: xác định actor, use case, yêu cầu, quy tắc nghiệp vụ và trạng thái từ SRS.",
        "Đối chiếu mã nguồn: kiểm tra route Next.js, controller/module NestJS, schema Prisma, package và test [2][3][6].",
        "Mô hình hóa: dùng sơ đồ use case, hoạt động, sequence, kiến trúc và ERD.",
        "Kiểm thử: phân biệt test plan trong workbook với kết quả được SRS ghi nhận; không suy luận pass chỉ từ code.",
    ]:
        add_bullet(doc, item)

    add_heading(doc, "1.6. Tiến độ thực hiện theo SRS", 2)
    sprint_rows = []
    for row in srs_rows("16_Ke_hoach_Sprint"):
        if len(row) >= 9:
            sprint_rows.append([row[0], row[1], row[2], row[7], row[8]])
    add_table(doc, ["Sprint", "Buổi", "Trọng tâm", "Trạng thái ghi trong SRS", "Ghi chú"], sprint_rows, font_size=8.5)
    add_para(doc, "SRS cập nhật ngày 27/11/2026. Sprint 6 (buổi 10) được ghi là đang làm; vì vậy những nội dung mang trạng thái này không được mô tả như đã nghiệm thu xong.", italic=True, indent=False, size=11)

    add_heading(doc, "1.7. Sản phẩm bàn giao", 2)
    for item in [
        "Mã nguồn monorepo gồm ứng dụng Next.js, API NestJS, Prisma schema, migration và cấu hình triển khai.",
        "Tài liệu SRS, tài liệu API/cơ sở dữ liệu/bảo mật/cài đặt/triển khai.",
        "Báo cáo Word, sơ đồ Draw.io/ảnh sơ đồ và workbook test case.",
        "Bản web demo được SRS ghi nhận: `talenthub-gray.vercel.app`; backend triển khai Render.",
    ]:
        add_bullet(doc, item)
    add_heading(doc, "1.8. Cấu trúc báo cáo", 2)
    add_para(doc, "Báo cáo có năm chương. Chương 1 nêu bài toán và phương pháp; Chương 2 trình bày nền tảng kỹ thuật; Chương 3 phân tích yêu cầu và mô hình nghiệp vụ; Chương 4 mô tả thiết kế, hiện thực, giao diện, kiểm thử và triển khai; Chương 5 tổng kết, hạn chế và hướng phát triển. Các phụ lục cung cấp hướng dẫn cài đặt, sử dụng, truy vết và checklist ảnh cần bổ sung.")


def chapter_2(doc: Document) -> None:
    doc.add_page_break()
    add_heading(doc, "CHƯƠNG 2: PHƯƠNG PHÁP LUẬN, CƠ SỞ KHOA HỌC VÀ THỰC TIỄN", 1)
    topics = [
        ("2.1. Hệ thống tuyển dụng trực tuyến", "Một hệ thống tuyển dụng trực tuyến quản lý nhu cầu tuyển, thông tin công việc, hồ sơ ứng viên và quá trình trao đổi. TalentHub tập trung vào job board kết hợp theo dõi ứng tuyển; không mô tả đây là hệ thống quản trị nhân sự toàn diện."),
        ("2.2. Phương pháp phát triển phần mềm", "Nhóm tổ chức yêu cầu theo backlog và kế hoạch sprint trong SRS, sau đó hiện thực từng miền nghiệp vụ. Báo cáo đối chiếu yêu cầu – thiết kế – code – kiểm thử thay vì chỉ liệt kê giao diện. Mốc sprint trong SRS phản ánh kế hoạch và tiến độ được khai báo, không phải nhật ký commit độc lập."),
        ("2.3. Kiến trúc web và client–server", "Trình duyệt tải ứng dụng Next.js; giao diện gọi API NestJS qua HTTP(S). API thực hiện xác thực, phân quyền, kiểm tra DTO, thao tác Prisma và gọi dịch vụ tích hợp. Việc tách web/API cho phép triển khai riêng nhưng làm phát sinh yêu cầu cấu hình CORS, URL API và cookie cross-origin."),
        ("2.4. Next.js và React", "Next.js App Router tổ chức route theo thư mục `apps/web/src/app`; React xây dựng thành phần giao diện. Tailwind CSS phục vụ bố cục và kiểu dáng, TanStack Query/Axios được khai báo trong ứng dụng để gọi và quản lý dữ liệu API. Mã route hiện thực bao phủ giao diện công khai, sinh viên, công ty, STAFF và SUPER_ADMIN [2][8]."),
        ("2.5. NestJS và REST API", "NestJS phân chia controller, service và module theo miền như auth, jobs, applications, CV, media, payments, conversations và moderation. API có prefix `/api/v1`, tài liệu OpenAPI/Swagger tại `/api/docs`. DTO và validation hỗ trợ kiểm tra đầu vào; guard kiểm soát quyền ở các route yêu cầu đăng nhập [3][7]."),
        ("2.6. Xác thực và phân quyền", "SRS mô tả access JWT ngắn hạn và refresh token qua cookie HttpOnly có rotation. Mật khẩu được băm bằng Argon2; hệ thống dùng `JwtAuthGuard` và `RolesGuard` để giới hạn route theo STUDENT, COMPANY, STAFF và SUPER_ADMIN. STAFF đảm nhiệm kiểm duyệt/vận hành, SUPER_ADMIN quản trị cấu hình; đây là hai vai trò riêng [1][3][4]."),
        ("2.7. MySQL và Prisma ORM", "MySQL lưu dữ liệu quan hệ; Prisma schema mô tả model, enum và liên kết. Các ràng buộc quan trọng gồm email duy nhất, mỗi cặp sinh viên–tin có tối đa một đơn, quyền sở hữu tin và snapshot phiên bản CV khi nộp. Migration/seed được dùng trong hướng dẫn cài đặt. Báo cáo không đưa thông tin kết nối hoặc dữ liệu tài khoản môi trường thật [3][4][9]."),
        ("2.8. Tệp riêng tư và Cloudinary", "Cloudinary đảm nhiệm lưu ảnh/logo/CV và tệp chat. Đường dẫn `secure_url` không được xem là cơ chế phân quyền; API cần kiểm tra chủ sở hữu, quan hệ đơn ứng tuyển hoặc tư cách thành viên hội thoại trước khi cấp signed URL/preview. SRS ghi nhận upload CV kiểm tra magic bytes."),
        ("2.9. Giao tiếp thời gian thực", "Socket.IO namespace `/chat` bổ sung giao tiếp thời gian thực cho module conversation. Dữ liệu hội thoại/tin nhắn vẫn cần được lưu và xác thực ở backend; các sự kiện presence, typing, đọc tin và tệp đính kèm phải được giới hạn theo thành viên conversation."),
        ("2.10. Thanh toán VNPAY và tính nhất quán", "Luồng VNPAY tạo giao dịch, redirect người dùng, nhận return/IPN và kiểm tra chữ ký. IPN phải idempotent để không cộng ví lặp khi callback gửi lại; trạng thái PaymentTransaction/WalletTransaction phản ánh kết quả. Môi trường hiện tại được SRS mô tả là Sandbox, không phải tích hợp tiền thật đã đối soát [1][13]."),
        ("2.11. Tích hợp Gemini và email", "Gemini hỗ trợ phân tích chung CV và so khớp CV–tin; kết quả có thể lưu theo loại phân tích và trạng thái. Tính năng phụ thuộc `GEMINI_API_KEY`, quota và khả năng truy cập dịch vụ. Email SMTP dùng cho xác thực; nếu cấu hình thiếu/sai, luồng email bị ảnh hưởng nhưng không làm thay đổi các chức năng độc lập khác."),
        ("2.12. Đánh giá giải pháp tương tự", "Các kênh mạng xã hội thuận tiện tiếp cận nhưng dữ liệu ứng tuyển phân tán; cổng tuyển dụng phổ biến thường có hệ sinh thái và lượng tin lớn; công cụ CV tập trung vào chuẩn hóa hồ sơ. TalentHub chọn phạm vi học thuật vừa đủ để tích hợp tin, hồ sơ, CV, ứng tuyển, kiểm duyệt, chat và thanh toán trong một sản phẩm. Bảng so sánh mang tính phân tích phạm vi, không phải kết quả benchmark thị trường."),
    ]
    for title, body in topics:
        add_heading(doc, title, 2)
        add_para(doc, body)
    add_table(
        doc,
        ["Lựa chọn", "Lý do trong TalentHub", "Đánh đổi/điểm cần lưu ý"],
        [
            ["Next.js + NestJS", "Cùng hệ sinh thái TypeScript; tách giao diện và nghiệp vụ.", "Cần quản lý contract, CORS và cấu hình deploy hai ứng dụng."],
            ["MySQL + Prisma", "Dữ liệu quan hệ, migration và schema khai báo.", "Migration cần tương thích phiên bản; kết nối môi trường phải được kiểm chứng."],
            ["Cloudinary", "Lưu trữ media ngoài máy chủ API.", "Phụ thuộc mạng, cấu hình quyền và quota bên thứ ba."],
            ["VNPAY Sandbox", "Cho phép mô phỏng quy trình thanh toán.", "Không được xem là đối soát giao dịch production."],
            ["Gemini API", "Hỗ trợ phân tích nội dung CV.", "Kết quả phụ thuộc API key, quota và chất lượng đầu vào."],
        ],
        font_size=9,
    )


def chapter_3(doc: Document) -> None:
    doc.add_page_break()
    add_heading(doc, "CHƯƠNG 3: THỰC TRẠNG, PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG", 1)
    add_heading(doc, "3.1. Thực trạng và vấn đề", 2)
    add_para(doc, "Theo SRS, sinh viên và doanh nghiệp đang sử dụng nhiều kênh rời rạc như mạng xã hội, tệp CV và email. Hệ quả là thông tin tuyển dụng, hồ sơ, phản hồi và trao đổi không đi cùng một luồng. Sinh viên gặp khó khăn khi tạo CV, so sánh cơ hội và theo dõi đơn; doanh nghiệp thiếu nơi đăng tin đã kiểm duyệt, xem ứng viên và cập nhật trạng thái tập trung [1, sheet 01].")
    add_heading(doc, "3.2. Giải pháp và ranh giới hệ thống", 2)
    add_para(doc, "TalentHub cung cấp giao diện theo vai trò, API tập trung và mô hình dữ liệu quan hệ. Tin do doanh nghiệp tạo ở trạng thái nháp, được gửi sang hàng chờ kiểm duyệt và chỉ hiển thị công khai khi được duyệt. Ứng viên dùng CV builder hoặc tệp CV, nộp đơn vào tin đủ điều kiện và theo dõi trạng thái. Nhà tuyển dụng xử lý hồ sơ của tin thuộc công ty; STAFF xử lý hàng chờ; SUPER_ADMIN quản lý cấu hình hệ thống.")

    add_heading(doc, "3.3. Tác nhân hệ thống", 2)
    actor_rows = []
    for row in srs_rows("03_Actors"):
        if row[0].startswith("ACT-") or row[0].lower().startswith("hệ thống"):
            actor_rows.append([row[0], row[1], row[2], row[3], row[4] if len(row) > 4 else ""])
    add_table(doc, ["Mã", "Tác nhân", "Vai trò", "Mục tiêu", "Quyền/phạm vi"], actor_rows, font_size=8.5)
    add_para(doc, "Super Admin được tạo bằng seed/bootstrap theo tài liệu; Staff và Super Admin không có đăng ký công khai tại `/dang-ky`. Guest không được nộp đơn hoặc lưu tin cá nhân.", italic=True, indent=False, size=11)

    add_heading(doc, "3.4. Yêu cầu chức năng", 2)
    fr_rows = []
    for row in srs_rows("04_Yeu_cau_chuc_nang"):
        fr_rows.append([row[0], row[1], row[2], row[3], row[7], row[8]])
    add_table(doc, ["Mã", "Yêu cầu", "Mô tả", "Actor", "Ưu tiên", "Route/API/ghi chú SRS"], fr_rows, font_size=8)
    add_para(doc, "Danh sách trên được trích từ sheet 04 của SRS phiên bản 1.0. Các ghi chú ở cột cuối được giữ lại để nhận diện điều kiện như API key, môi trường thanh toán Sandbox và các trường hợp kiểm thử cần chạy lại [1].", italic=True, indent=False, size=10)

    add_heading(doc, "3.5. Yêu cầu phi chức năng", 2)
    nfr_rows = []
    for row in srs_rows("05_Yeu_cau_phi_CN"):
        nfr_rows.append([row[0], row[1], row[2], row[3], row[4], row[5]])
    add_table(doc, ["Mã", "Nhóm", "Yêu cầu", "Tiêu chí chấp nhận", "Cách kiểm chứng", "Ghi chú"], nfr_rows, font_size=8)

    add_heading(doc, "3.6. Use case", 2)
    uc_rows = []
    for row in srs_rows("06_Danh_sach_Use_case"):
        uc_rows.append([row[0], row[1], row[2], row[3], row[4], row[5]])
    add_table(doc, ["Mã", "Tên use case", "Actor", "Ưu tiên", "Hiện trạng SRS", "Route/FR/ghi chú"], uc_rows, font_size=8)
    add_para(doc, "Danh sách use case bao gồm 23 mục UC-01 đến UC-23; các use case có liên kết chéo với FR trong sheet 13. Mục “đã có trên web” mô tả trạng thái khai báo ở SRS, không thay thế việc chạy lại từng ca kiểm thử [1][2][3].")

    add_heading(doc, "3.7. Quy tắc nghiệp vụ", 2)
    br_rows = []
    for row in srs_rows("09_Quy_tac_nghiep_vu"):
        br_rows.append([row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7]])
    add_table(doc, ["Mã", "Quy tắc", "Mô tả", "Module", "Điều kiện", "Kết quả", "Ngoại lệ", "FR/UC"], br_rows, font_size=7.5)

    add_heading(doc, "3.8. Trạng thái và chuyển tiếp", 2)
    status_rows = []
    for row in srs_rows("10_Trang_thai"):
        status_rows.append([row[0], row[1], row[2], row[3], row[4], row[5] if len(row) > 5 else ""])
    add_table(doc, ["Mã", "Trạng thái", "Đối tượng", "Ý nghĩa", "Chuyển từ", "Ghi chú"], status_rows, font_size=8)
    add_para(doc, "Các trạng thái đơn ứng tuyển phản ánh pipeline tuyển dụng. Ứng viên chỉ rút đơn khi SUBMITTED hoặc REVIEWING; trạng thái sau đó thuộc quyền xử lý nhà tuyển dụng theo nghiệp vụ. Tin DRAFT/PENDING/PAUSED/CLOSED/EXPIRED/REMOVED không được hiển thị như tin đang tuyển.")

    add_heading(doc, "3.9. Sơ đồ use case và hoạt động", 2)
    for number, caption, image in FIGURES[:3]:
        add_figure(doc, number, caption, image)
    add_para(doc, "Hình ERD nguồn được lưu tại `TALENTHUB_REPORT/diagrams/erd.drawio`. Trong phiên bản báo cáo này, sơ đồ ERD được để làm vị trí xuất/chèn riêng nếu cần hình ảnh raster; danh sách thực thể và quan hệ được mô tả tại Chương 4.")

    add_heading(doc, "3.10. Đặc tả một số use case trọng tâm", 2)
    use_case_specs = [
        ("UC-01 – Đăng ký tài khoản", "Actor: Guest. Tiền điều kiện: email chưa được sử dụng. Luồng: chọn vai trò sinh viên hoặc công ty, nhập thông tin, API kiểm tra email và băm mật khẩu bằng Argon2, tạo User PENDING cùng profile phù hợp; tài khoản công ty có CompanyProfile và quota. Ngoại lệ: email trùng bị từ chối, không tạo tài khoản thứ hai."),
        ("UC-06 – Tìm kiếm và xem tin", "Actor: Guest/Sinh viên. Luồng: mở danh sách việc, lọc theo từ khóa/ngành/địa điểm, mở chi tiết tin và xem lịch/công ty. Chỉ tin APPROVED còn hạn được hiển thị công khai. SRS ghi TC-035/TC-036 tìm kiếm/gợi ý cần chạy lại."),
        ("UC-11/12 – Ứng tuyển và rút hồ sơ", "Actor: Sinh viên. Điều kiện: đã đăng nhập, có CV và tin APPROVED còn hạn. Luồng: chọn CV/version, gửi application; hệ thống chặn đơn trùng trên cùng cặp sinh viên–tin. Sinh viên theo dõi trạng thái; chỉ rút khi SUBMITTED hoặc REVIEWING."),
        ("UC-14 – Đăng tin và gửi duyệt", "Actor: Nhà tuyển dụng. Luồng: tạo DRAFT, sửa nội dung, xem báo giá, sử dụng lượt NORMAL miễn phí nếu còn hoặc chọn gói/khuyến mãi, thanh toán qua ví/VNPAY rồi chuyển tin sang PENDING. Không thanh toán thành công thì không gửi duyệt."),
        ("UC-16/17 – Duyệt tin và xác minh công ty", "Actor: STAFF/SUPER_ADMIN. Tin PENDING được approve hoặc reject; thao tác ghi lịch sử kiểm duyệt. Hồ sơ doanh nghiệp được chuyển VERIFIED hoặc REJECTED. Nhà tuyển dụng không tự xác minh công ty."),
        ("UC-20 – Nhắn tin", "Actor: Sinh viên/Nhà tuyển dụng. Hội thoại có thể DIRECT hoặc gắn với APPLICATION. Socket.IO gửi sự kiện realtime; người ngoài conversation không được đọc nội dung hay lấy signed URL tệp."),
        ("UC-22 – Nạp ví VNPAY", "Actor: Nhà tuyển dụng. Luồng: tạo giao dịch, redirect sang VNPAY Sandbox, nhận return/IPN, kiểm tra chữ ký và chỉ fulfill nếu giao dịch chưa SUCCESS. Callback lặp không được cộng ví lần hai."),
        ("UC-23 – Quản trị", "Actor: SUPER_ADMIN/STAFF với quyền khác nhau. SUPER_ADMIN quản lý nhân sự, bảng giá và chi phí; STAFF xử lý nghiệp vụ vận hành theo quyền giới hạn. Không dùng route UI thay cho kiểm soát RBAC tại API."),
    ]
    for title, body in use_case_specs:
        add_heading(doc, title, 3)
        add_para(doc, body)

    add_heading(doc, "3.11. Giả định, phụ thuộc và rủi ro", 2)
    for item in [
        "MySQL, Cloudinary, SMTP, Gemini và VNPAY cần được cấu hình riêng; thiếu biến môi trường có thể làm hỏng chức năng phụ thuộc.",
        "VNPAY đang ở Sandbox; không suy ra giao dịch production hoặc số tiền doanh thu thật.",
        "AI trả kết quả theo dịch vụ bên ngoài; không xem nội dung phân tích là quyết định tuyển dụng tự động.",
        "SRS ghi nhận NFR-08 desktop và một lỗi responsive TC-083; cần xác nhận kỳ vọng thiết bị trước nghiệm thu.",
        "Một số trạng thái trong SRS là quy trình nghiệp vụ mục tiêu; trạng thái thực tế phải được đối chiếu enum/service trước khi trình bày như hành vi đã kiểm chứng.",
    ]:
        add_bullet(doc, item)


def chapter_4(doc: Document) -> None:
    doc.add_page_break()
    add_heading(doc, "CHƯƠNG 4: KẾT QUẢ NGHIÊN CỨU VÀ TRIỂN KHAI", 1)
    add_heading(doc, "4.1. Kiến trúc tổng thể", 2)
    add_para(doc, "TalentHub là monorepo npm workspaces gồm `apps/web` và `apps/api`. Giao diện Next.js giao tiếp REST với NestJS; backend chịu trách nhiệm nghiệp vụ, bảo vệ route và truy cập MySQL qua Prisma. Cloudinary lưu media; VNPAY xử lý luồng thanh toán; Gemini phân tích CV; Socket.IO cung cấp chat. Theo mô tả deploy, frontend chạy trên Vercel và API trên Render.")
    add_figure(doc, "4.4", "Kiến trúc triển khai TalentHub", "system_architecture.png")
    add_para(doc, "Một số yêu cầu vận hành đi kèm kiến trúc: `NEXT_PUBLIC_API_URL` trên web; `WEB_URL`/CORS trên API; xác thực cookie cross-origin cần đúng Secure/SameSite; socket sử dụng cùng host API. Giá trị secret chỉ cấu hình ở môi trường deploy, không đưa vào báo cáo.")

    add_heading(doc, "4.2. Công nghệ và cấu trúc module", 2)
    add_table(
        doc,
        ["Lớp", "Thành phần", "Vai trò"],
        [
            ["Frontend", "Next.js 15, React 19, TypeScript, Tailwind CSS", "Route, form, trang vai trò, hiển thị dữ liệu"],
            ["API", "NestJS 11, TypeScript, Swagger", "REST `/api/v1`, DTO, guard, logic theo module"],
            ["Dữ liệu", "MySQL 8, Prisma ORM", "Quan hệ nghiệp vụ, migration, seed"],
            ["Xác thực", "JWT, refresh HttpOnly, Argon2, RolesGuard", "Đăng nhập, phiên, kiểm soát quyền"],
            ["Media", "Cloudinary", "CV, logo công ty, avatar, tệp chat"],
            ["Thanh toán", "VNPAY Sandbox, company wallet", "Tạo giao dịch, return/IPN, ghi sổ ví"],
            ["AI", "Google Gemini API", "Phân tích tổng quát và so khớp CV–tin"],
            ["Realtime", "Socket.IO", "Chat và sự kiện cuộc trò chuyện"],
            ["Triển khai", "Vercel / Render", "Web và API triển khai độc lập"],
        ],
        font_size=9,
    )
    controllers = sorted(
        path.relative_to(REPO / "apps" / "api" / "src").as_posix()
        for path in (REPO / "apps" / "api" / "src").rglob("*.controller.ts")
    )
    add_para(doc, f"Trong snapshot repository được kiểm tra, có {len(controllers)} tệp controller NestJS. Các controller nằm trong các module auth, jobs, applications, cvs, media, payments, wallet, conversations, admin, moderation, reports, reviews, notifications, pricing, categories, locations, students, companies và các module liên quan [3].")
    add_table(doc, ["#", "Tệp controller (tương đối apps/api/src)"], [[str(index), path] for index, path in enumerate(controllers, 1)], font_size=9, caption="Danh sách controller NestJS")

    add_heading(doc, "4.3. Mô hình dữ liệu", 2)
    schema_path = REPO / "apps" / "api" / "prisma" / "schema.prisma"
    schema = schema_path.read_text(encoding="utf-8")
    models = re.findall(r"^model\s+(\w+)\s*\{", schema, flags=re.MULTILINE)
    add_para(doc, f"Schema Prisma hiện có {len(models)} model. Theo SRS, dữ liệu được chia thành tài khoản/hồ sơ, tuyển dụng, CV/AI/media, thanh toán/ví, chat/thông báo, kiểm duyệt và quản trị. Tài liệu DATABASE.md mô tả một phần bảng nghiệp vụ lõi; con số model trong bảng dưới đây được đếm trực tiếp từ schema.prisma tại snapshot báo cáo [1][3][4].")
    add_table(doc, ["Nhóm", "Model đọc từ schema.prisma"], [
        ["Tài khoản và hồ sơ", ", ".join(name for name in models if re.search(r"user|profile|token", name, re.I))],
        ["Tuyển dụng", ", ".join(name for name in models if re.search(r"job|application|categor|location|saved", name, re.I))],
        ["CV, AI và media", ", ".join(name for name in models if re.search(r"cv|media|asset", name, re.I))],
        ["Thanh toán và ví", ", ".join(name for name in models if re.search(r"order|payment|wallet|pricing|quota|promotion", name, re.I))],
        ["Chat và thông báo", ", ".join(name for name in models if re.search(r"conversation|message|notification", name, re.I))],
        ["Kiểm duyệt và quản trị", ", ".join(name for name in models if re.search(r"report|review|moderation|audit|expense", name, re.I))],
    ], font_size=8.5, caption="Các model dữ liệu trong schema Prisma")
    add_para(doc, "Quan hệ/ràng buộc đáng chú ý: applications liên kết Job, sinh viên và phiên bản CV; unique(job, student) chặn nộp trùng; CompanyProfile gắn với một user; Job có công ty sở hữu và trạng thái; refresh token được lưu dạng hash/revocation; giao dịch thanh toán có mã tham chiếu duy nhất; ví dùng transaction để ghi nhận nạp/trừ. Cần tham chiếu schema thực tế khi thay đổi tên trường.")
    add_para(doc, "[VỊ TRÍ CHÈN HÌNH 4.36: ERD từ TALENTHUB_REPORT/diagrams/erd.drawio; xuất PNG để chèn tại đây]", bold=True, indent=False)
    add_caption(doc, "Hình 4.36. Mô hình dữ liệu ERD theo schema Prisma", figure=True)

    add_heading(doc, "4.4. Module giao diện và quy trình theo vai trò", 2)
    page_count = len(list((REPO / "apps" / "web" / "src" / "app").rglob("page.tsx")))
    add_para(doc, f"Đếm tại repository có {page_count} tệp `page.tsx`. SRS phân loại giao diện theo Guest, STUDENT, COMPANY, STAFF và SUPER_ADMIN. Bảng sau tập trung các route chính; các route động được ghi ở dạng `[id]` hoặc `[slug]`.")
    add_table(doc, ["Vai trò", "Route/chức năng", "Kết quả nghiệp vụ"], [
        ["Guest", "/, /dang-ky, /dang-nhap, /viec-lam, /viec-lam/[slug]", "Xem và tìm tin đã duyệt; đăng ký/đăng nhập."],
        ["STUDENT", "/sinh-vien/ho-so, /sinh-vien/cv, /sinh-vien/ung-tuyen, /sinh-vien/viec-da-luu, /tin-nhan", "Cập nhật hồ sơ, quản lý CV, nộp/theo dõi đơn, lưu tin, nhắn tin."],
        ["COMPANY", "/cong-ty/ho-so, /cong-ty/tin-tuyen-dung, /cong-ty/vi-tien, /cong-ty/thanh-toan", "Quản lý hồ sơ/tin, theo dõi ứng viên, ví và thanh toán."],
        ["STAFF", "/staff/tin-cho-duyet, /staff/cong-ty-xac-minh, /staff/bao-cao, /staff/danh-gia, /staff/nhat-ky", "Kiểm duyệt tin/doanh nghiệp, xử lý báo cáo/đánh giá và nhật ký."],
        ["SUPER_ADMIN", "/admin/tong-quan, /admin/tai-khoan, /admin/nhan-vien, /admin/bang-gia, /admin/chi-phi", "Quản trị nhân sự, giá, chi phí và tổng quan."],
    ], font_size=8.5)

    add_heading(doc, "4.5. Hình ảnh giao diện cần bổ sung", 2)
    add_para(doc, "Các ảnh dưới đây chưa được nhúng vì cần chụp giao diện chạy với tài khoản và dữ liệu phù hợp. Hãy thay dòng `[DÁN ẢNH ...]` bằng ảnh chụp thật; che email, số điện thoại, dữ liệu ứng viên và thông tin quản trị nhạy cảm trước khi nộp. Độ phân giải khuyến nghị từ 1280 px chiều ngang, không để lộ token/secret hoặc URL signed còn hiệu lực.")
    role_groups = [
        ("Khách", {"H01", "H02", "H04"}),
        ("Sinh viên", {"H03", "H05", "H06", "H07", "H08", "H09", "H10", "H11", "H12", "H13", "H14"}),
        ("Nhà tuyển dụng", {"H15", "H16", "H17", "H18", "H19", "H20", "H21"}),
        ("STAFF", {"H22", "H23"}),
        ("SUPER_ADMIN", {"H24", "H25"}),
        ("Kỹ thuật", {"H26"}),
    ]
    figure_number = 10
    for group_index, (role, screenshot_ids) in enumerate(role_groups, 1):
        group = [item for item in SCREENSHOTS if item[0] in screenshot_ids]
        if not group:
            continue
        add_heading(doc, f"4.5.{group_index}. Giao diện {role}", 3)
        for screenshot_id, title, actor, route in group:
            number = f"4.{figure_number}"
            add_para(doc, f"Hình {number}. {title} — {screenshot_id} ({actor}; {route})", bold=True, indent=False, size=11)
            add_para(doc, f"[DÁN ẢNH {screenshot_id}: {title}. Chụp tại route/hành động: {route}]", bold=True, indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, size=11)
            figure_number += 1

    add_heading(doc, "4.6. Luồng nghiệp vụ chính", 2)
    flows = [
        ("4.6.1. Đăng ký và phiên đăng nhập", "Guest chọn đăng ký sinh viên hoặc công ty. API kiểm tra email và dữ liệu, băm mật khẩu Argon2, tạo account/profile. Đăng nhập trả access token và refresh cookie theo cấu hình. Guard xác thực các request riêng tư; RolesGuard áp dụng vai trò. Đổi mật khẩu và xác thực email có route riêng. Không mô tả OAuth vì SRS ghi hệ thống chưa có Google OAuth."),
        ("4.6.2. Tạo tin, thanh toán và kiểm duyệt", "COMPANY tạo DRAFT và cập nhật tin. Posting quote xác định lượt miễn phí/giá và promotion; sử dụng ví hoặc redirect VNPAY. Tin sau khi thanh toán/đăng hợp lệ chuyển PENDING. STAFF/SUPER_ADMIN duyệt hoặc từ chối, ghi lịch sử/moderation log. Tin APPROVED và còn hạn mới xuất hiện ở tìm kiếm công khai."),
        ("4.6.3. CV, ứng tuyển và xử lý hồ sơ", "STUDENT tạo CV bằng builder hoặc upload file; CV builder có các mẫu theo UI/SRS và export PDF. Khi ứng tuyển, hệ thống gắn phiên bản CV, chặn đơn trùng. COMPANY chỉ truy cập đơn thuộc tin của mình; có thể xem CV và chuyển trạng thái theo pipeline. Ứng viên xem danh sách và rút ở trạng thái được phép."),
        ("4.6.4. Tin nhắn và tệp", "Conversation có loại DIRECT hoặc APPLICATION. Backend kiểm tra quyền thành viên; Socket.IO cung cấp các sự kiện realtime. Tệp được lưu thông qua media service và chỉ cấp quyền truy cập khi thỏa điều kiện chủ sở hữu/thành viên/quan hệ ứng tuyển."),
        ("4.6.5. AI CV", "Người dùng có CV gọi tính năng phân tích chung hoặc job-match; nhà tuyển dụng chỉ phân tích ứng viên đã nộp vào tin thuộc công ty. Kết quả phụ thuộc Gemini API key/quota; lỗi tích hợp cần được phản ánh thành trạng thái FAILED thay vì xem như tính năng luôn sẵn sàng."),
    ]
    for title, body in flows:
        add_heading(doc, title, 3)
        add_para(doc, body)
    for number, caption, image in FIGURES[3:]:
        add_figure(doc, number, caption, image)

    add_heading(doc, "4.7. Kiểm thử và kết quả", 2)
    add_para(doc, "Báo cáo tách biệt ba loại bằng chứng: (1) test case đã được viết; (2) kết quả được ghi trong SRS/poster; (3) kết quả chạy lại trong phiên lập báo cáo. Không dùng source code hoặc việc build thành công để thay cho một ca kiểm thử nghiệp vụ [1][6].")
    add_table(doc, ["Nguồn", "Số lượng/kết quả", "Cách diễn giải"], [
        ["SRS 27/11/2026 – sheet Theo dõi/Tiêu chí", "Poster ghi 83 ca, 79 đạt, 4 chưa đạt.", "Kết quả được SRS dẫn lại; báo cáo này không tái chạy 83 ca vì bộ test poster không có trong repository."],
        ["Các ca cần xử lý", "TC-035, TC-036, TC-078, TC-083.", "TC-035/036: tìm kiếm/gợi ý; TC-078: test mong bcrypt trong khi code dùng Argon2; TC-083: responsive. TC-078 là sai khác kỳ vọng, không kết luận Argon2 là lỗi."],
        ["TalentHub_TestCases.xlsx", "121 test case; cột lần chạy để trống.", "Workbook trong repository xác nhận bộ kiểm thử đã soạn nhưng chưa ghi nhận thực thi; không gán Pass/Fail."],
        ["Test tự động trong repository", "Có Jest spec và Playwright smoke/VNPAY IPN.", "Cần chạy bằng môi trường/DB phù hợp và lưu log kết quả trước khi khẳng định pass."],
    ], font_size=8.5)
    add_para(doc, "Đề xuất trước nghiệm thu: chạy lại TC-035/036 trên dữ liệu cố định; sửa tiêu chí TC-078 theo Argon2 hoặc yêu cầu SRS được thống nhất; kiểm tra TC-083 trên viewport mục tiêu; chạy E2E đăng nhập → tìm tin → nộp đơn → nhà tuyển dụng xử lý; ghi ngày, môi trường và bằng chứng từng lần chạy.")

    add_heading(doc, "4.8. Triển khai và cấu hình", 2)
    add_para(doc, "Tài liệu repository hướng dẫn Node.js từ phiên bản 20 trở lên, MySQL 8 hoặc dịch vụ MySQL tương thích, cài dependencies tại root, tạo `.env` từ `.env.example`, migrate/seed rồi chạy API và web. Deploy web theo `docs/DEPLOY_VERCEL.md`; API theo `docs/DEPLOY_RENDER.md`. Health endpoint là `/api/v1/health`, Swagger là `/api/docs` [4][5].")
    add_para(doc, "Các biến API key, JWT secret, SMTP password, VNPAY hash secret và DATABASE_URL chỉ đặt trong môi trường cục bộ/hosting; tuyệt đối không ghi giá trị vào báo cáo. Cấu hình demo phải kiểm tra CORS, cookie, URL web/API, SSL database, Cloudinary và giới hạn dịch vụ Gemini/VNPAY.")

    add_heading(doc, "4.9. Đánh giá và phân công", 2)
    add_para(doc, "Kết quả đạt được ở mức mã nguồn: luồng tuyển dụng có kiểm duyệt, CV và ứng tuyển; phân quyền bốn role; các module mở rộng cho ví, VNPAY Sandbox, chat và AI. Kết quả còn cần xác nhận bằng test run; các tính năng có phụ thuộc bên thứ ba chỉ được xem là sẵn sàng khi env và dịch vụ thực tế hoạt động.")
    add_table(doc, ["Thành viên", "Phân công theo sheet Phan_vai_tro", "Lưu ý xác nhận"], [
        ["Nguyễn Phạm Quang Thiện", "Frontend/backend, API, kết nối CSDL; tích hợp các module auth, hồ sơ, tin, CV, ứng tuyển, ví, chat và admin.", "SRS ghi phụ trách demo và sửa lỗi; nhóm xác nhận lại tỷ lệ đóng góp trước khi nộp."],
        ["Nguyễn Ái Băng Nhi", "Phân tích/đặc tả yêu cầu, thiết kế chức năng, tài liệu SRS, sơ đồ kiến trúc.", "Rà lại nội dung yêu cầu và tiêu chí nghiệm thu."],
        ["Nguyễn Hoàng Cẩm Trúc", "Thiết kế ERD/use case và thực hiện kiểm thử phần mềm.", "Theo dõi lỗi đã nêu và hoàn thiện E2E."],
    ], font_size=9)
    add_para(doc, "Phân công trên được lấy từ SRS; cần để các thành viên xác nhận trách nhiệm và phần đóng góp thực tế, không dùng bảng này thay cho xác nhận cá nhân.")


def chapter_5(doc: Document) -> None:
    doc.add_page_break()
    add_heading(doc, "CHƯƠNG 5: KẾT LUẬN VÀ ĐỀ XUẤT", 1)
    add_heading(doc, "5.1. Kết luận", 2)
    add_para(doc, "Nhóm đã phân tích và xây dựng TalentHub theo hướng nền tảng tuyển dụng trực tuyến, phân tách giao diện, API và dữ liệu. Báo cáo đã mô tả actor, 25 FR, 10 NFR, 23 use case, 15 quy tắc nghiệp vụ, trạng thái và kiến trúc triển khai. Đối chiếu repository xác nhận các thành phần Next.js 15, NestJS 11, Prisma/MySQL, bốn role chính, 35 trang web, 23 controller và 38 model Prisma.")
    add_para(doc, "Sản phẩm tích hợp nghiệp vụ đăng tin, kiểm duyệt, tìm việc, CV, ứng tuyển, quản lý ứng viên, thông báo, chat, quản trị, thanh toán Sandbox và AI có điều kiện. Báo cáo cố ý phân biệt hành vi đã có trong code với kết quả đã được chạy kiểm thử, tránh khẳng định mức độ ổn định khi thiếu log hoặc cấu hình dịch vụ.")
    add_heading(doc, "5.2. Hạn chế", 2)
    for item in [
        "SRS ghi nhận bốn case chưa đạt/chưa thống nhất; TC-035/036 tìm kiếm cần kiểm tra, TC-078 cần sửa kỳ vọng test theo Argon2, TC-083 phản ánh responsive.",
        "Workbook 121 test case chưa có kết quả thực thi; phạm vi E2E xuyên suốt đăng nhập đến ứng tuyển còn thiếu.",
        "VNPAY chỉ ở Sandbox; chưa có bằng chứng đối soát production.",
        "AI, SMTP và Cloudinary phụ thuộc dịch vụ/secret ngoài repository; khả năng sử dụng khi demo không mặc định luôn sẵn sàng.",
        "Sản phẩm hiện không cung cấp native mobile; EmploymentType chỉ FULL_TIME dù có trường lịch làm việc PART_TIME.",
        "Chưa có dữ liệu đủ tin cậy để đánh giá số lượng người dùng, tỷ lệ tuyển thành công, hiệu năng hoặc SLA.",
    ]:
        add_bullet(doc, item)
    add_heading(doc, "5.3. Kiến nghị", 2)
    for item in [
        "Chạy và lưu bằng chứng cho toàn bộ workbook test case, ghi phiên bản commit, môi trường, ngày chạy và người thực hiện.",
        "Ưu tiên khắc phục/đánh giá lại TC-035 và TC-036; chốt tiêu chí responsive; cập nhật TC-078 theo thuật toán hash thực tế.",
        "Hoàn thiện E2E cho luồng đăng ký/đăng nhập, đăng tin/duyệt, ứng tuyển, CV riêng tư, chat và IPN idempotent.",
        "Kiểm tra quyền truy cập cho API nhạy cảm và media trong cấu hình production; không chỉ kiểm tra giao diện.",
        "Cập nhật SRS, báo cáo và poster từ cùng một phiên bản nguồn; ghi rõ đâu là kết quả trong code, đâu là test run và đâu là kế hoạch.",
    ]:
        add_bullet(doc, item)
    add_heading(doc, "5.4. Hướng phát triển", 2)
    add_para(doc, "Các hướng sau là đề xuất, chưa mô tả như chức năng đã hoàn thành: mở rộng loại hình tuyển dụng nếu nhóm muốn đáp ứng việc làm bán thời gian/gig; bổ sung thông báo ngoài ứng dụng; nâng cấp dashboard và báo cáo vận hành; tăng cường kiểm thử tải và bảo mật; xây dựng mobile client; cải tiến tìm kiếm và matching có đánh giá định lượng; tiến tới tích hợp cổng thanh toán production sau khi đáp ứng yêu cầu pháp lý/vận hành.")


def add_references_and_appendices(doc: Document) -> None:
    doc.add_page_break()
    add_heading(doc, "DANH MỤC CÁC CÔNG TRÌNH ĐÃ CÔNG BỐ", 1)
    add_para(
        doc,
        "Trong SRS và repository được đối chiếu, nhóm chưa ghi nhận công trình khoa học đã công bố. "
        "Các thành viên cần xác nhận nội dung này trước khi nộp bản cuối.",
        indent=False,
    )
    doc.add_page_break()
    add_heading(doc, "TÀI LIỆU THAM KHẢO", 1)
    references = [
        "[1] Nhóm TalentHub, SRS_28_da_dien.xlsx, phiên bản 1.0, cập nhật ngày 27/11/2026.",
        "[2] Repository Thien1707/talenthub, `apps/web/src/app`, các route giao diện Next.js.",
        "[3] Repository Thien1707/talenthub, `apps/api/src` và `apps/api/prisma/schema.prisma`.",
        "[4] Nhóm TalentHub, `README.md`, `docs/API.md`, `docs/DATABASE.md`, `docs/SECURITY.md`, `docs/SETUP.md`.",
        "[5] Nhóm TalentHub, `docs/DEPLOY_VERCEL.md`, `docs/DEPLOY_RENDER.md`, `docs/IMPLEMENTATION_PLAN.md`.",
        "[6] Nhóm TalentHub, `TALENTHUB_REPORT/TalentHub_TestCases.xlsx`; bộ test case trong repository, các cột thực thi để trống.",
        "[7] NestJS Documentation, https://docs.nestjs.com/.",
        "[8] Next.js Documentation, https://nextjs.org/docs.",
        "[9] Prisma Documentation, https://www.prisma.io/docs/.",
        "[10] IETF, RFC 7519: JSON Web Token (JWT), https://www.rfc-editor.org/rfc/rfc7519.",
        "[11] Cloudinary Documentation, https://cloudinary.com/documentation.",
        "[12] Google AI for Developers, Gemini API Documentation, https://ai.google.dev/gemini-api/docs.",
        "[13] VNPAY, tài liệu tích hợp thanh toán dành cho đơn vị tích hợp; tham chiếu cấu hình Sandbox, không trích secret.",
        "[14] Tài liệu hướng dẫn trình bày Chuyên đề tốt nghiệp 2, Khoa Công nghệ Thông tin, Trường Đại học Văn Lang (tài liệu mẫu do giảng viên cung cấp).",
    ]
    for reference in references:
        add_para(doc, reference, indent=False, size=11)

    doc.add_page_break()
    add_heading(doc, "PHỤ LỤC", 1)
    add_heading(doc, "Phụ lục A. Hướng dẫn cài đặt", 2)
    add_para(doc, "Yêu cầu: Node.js ≥ 20, MySQL 8 hoặc dịch vụ tương thích; tài khoản Cloudinary/Gemini/VNPAY/SMTP chỉ cần nếu thử phần tương ứng. Thực hiện từ thư mục repository:")
    for step in [
        "Cài dependencies ở root: `npm install`.",
        "Sao chép `apps/api/.env.example` thành `apps/api/.env` và `apps/web/.env.example` thành `apps/web/.env.local`; nhập URL/secret local an toàn.",
        "Tạo cơ sở dữ liệu và cấu hình `DATABASE_URL`; chạy `npm run db:generate`, `npm run db:migrate`, `npm run db:seed`.",
        "Khởi chạy API bằng `npm run dev:api` và web bằng `npm run dev:web`.",
        "Kiểm tra health `/api/v1/health`, Swagger `/api/docs`, web `http://localhost:3000`.",
    ]:
        add_bullet(doc, step, numbered=True)
    add_para(doc, "Các lệnh và tùy chọn SSL/MySQL cụ thể xem `docs/SETUP.md`. Không chép giá trị `.env` vào báo cáo hoặc ảnh chụp.", italic=True, indent=False)

    add_heading(doc, "Phụ lục B. Hướng dẫn sử dụng theo vai trò", 2)
    add_table(doc, ["Vai trò", "Thao tác chính"], [
        ["Guest", "Mở trang chủ/tìm việc, lọc và xem tin đã duyệt; đăng ký tài khoản sinh viên hoặc công ty."],
        ["STUDENT", "Hoàn thiện hồ sơ; tạo/tải CV; tìm việc; nộp CV; theo dõi/rút đơn theo trạng thái; lưu tin; dùng chat/thông báo."],
        ["COMPANY", "Cập nhật hồ sơ; tạo/sửa tin; xem báo giá và thanh toán; theo dõi ứng viên, xem hồ sơ được phép; trao đổi."],
        ["STAFF", "Duyệt/từ chối tin; xác minh công ty; xử lý báo cáo/đánh giá và xem nhật ký theo quyền."],
        ["SUPER_ADMIN", "Quản lý tài khoản/nhân viên, bảng giá, chi phí và dashboard."],
    ], font_size=9)

    add_heading(doc, "Phụ lục C. Ma trận truy vết Use Case – Functional Requirement", 2)
    trace_rows = []
    for row in srs_rows("13_Truy_vet_UC-FR"):
        trace_rows.append(row[:2])
    add_table(doc, ["Use Case", "Yêu cầu chức năng liên quan"], trace_rows, font_size=9)

    add_heading(doc, "Phụ lục D. Phạm vi và giới hạn kiểm thử", 2)
    add_para(doc, "SRS ghi kết quả poster 83 ca (79 đạt, 4 fail/chưa thống nhất) và chỉ rõ TC-035, TC-036, TC-078, TC-083. Tuy nhiên, file poster/test run không có trong repository để đối chiếu từng bước. Workbook `TalentHub_TestCases.xlsx` có 121 ID từ TC-001 đến TC-121; phần “Phạm vi & dữ liệu” ghi chưa chạy và các cột lần 1/lần 2 để trống. Do đó, bản nộp cuối cần bổ sung biên bản chạy test thực tế, không tự điền trạng thái dựa trên tài liệu này.")
    add_table(doc, ["Mã", "Ghi nhận trong SRS", "Việc cần làm"], [
        ["TC-035, TC-036", "Lỗi tìm kiếm/gợi ý được ghi nhận.", "Chạy lại với dữ liệu ổn định, ghi điều kiện và kết quả."],
        ["TC-078", "Bài test mong bcrypt nhưng code dùng Argon2.", "Sửa test/spec để khớp yêu cầu Argon2 hoặc có phê duyệt thay đổi."],
        ["TC-083", "Responsive được ghi nhận chưa đạt.", "Xác nhận viewport mục tiêu và ghi ảnh/bằng chứng."],
        ["E2E đăng nhập–ứng tuyển", "SRS nêu còn thiếu coverage xuyên suốt.", "Bổ sung Playwright/API test, lưu log và kết quả."],
    ], font_size=9)

    add_heading(doc, "Phụ lục E. Danh mục ảnh giao diện cần chụp", 2)
    add_para(doc, "Chụp trên môi trường demo hoặc local đã cấu hình API, tối thiểu 1280 px ngang. Mỗi ảnh nên thể hiện đủ tiêu đề màn hình và trạng thái dữ liệu, tránh lộ thông tin cá nhân/secret.")
    add_table(doc, ["Mã", "Màn hình", "Vai trò", "Route/hành động", "Vị trí trong Chương 4"], [
        [screenshot_id, title, actor, route, f"Hình 4.{10 + index}"]
        for index, (screenshot_id, title, actor, route) in enumerate(SCREENSHOTS)
    ], font_size=8.5)

    add_heading(doc, "Phụ lục F. Mã nguồn và tài liệu", 2)
    add_para(doc, "Repository: https://github.com/Thien1707/talenthub (cần xác nhận quyền truy cập/public trước khi nộp).", indent=False)
    add_para(doc, "API local: `http://localhost:4000/api/v1`; Swagger local: `http://localhost:4000/api/docs`. URL production phải cập nhật theo deploy thực tế và không đưa token/secret vào báo cáo.", indent=False)
    add_para(doc, "Sơ đồ Draw.io: `TALENTHUB_REPORT/diagrams/`; ảnh sơ đồ sẵn có: `TALENTHUB_REPORT/diagram_exports/`.", indent=False)
    add_heading(doc, "Phụ lục G. Nội dung nhóm cần xác nhận trước khi nộp", 2)
    for item in [
        "Bổ sung chữ ký, ngày tháng và lời cảm ơn theo yêu cầu của giảng viên.",
        "Xác nhận tên đề tài, chuyên ngành, mã số sinh viên và phân công/đóng góp cá nhân.",
        "Cập nhật mục lục và danh mục sau khi chèn ảnh, cập nhật số trang trong Word.",
        "Chạy lại test, cập nhật kết quả và xử lý khác biệt giữa poster 83 ca với workbook 121 ca.",
        "Bổ sung ảnh UI H01–H26 và ERD PNG; xóa dòng placeholder sau khi đã chèn ảnh.",
        "Kiểm tra URL source code và demo; ghi rõ trạng thái VNPAY Sandbox.",
        "Đưa tài liệu qua quy trình kiểm tra trùng lặp của khoa; không tự điền kết quả chưa được cấp.",
    ]:
        add_bullet(doc, item)


def create_document() -> Document:
    global REPORT_BODY_ENABLED, CURRENT_HEADING, TABLE_CAPTIONS, TABLE_LIST_PARAGRAPH
    REPORT_BODY_ENABLED = False
    CURRENT_HEADING = ""
    TABLE_CAPTIONS = []
    TABLE_LIST_PARAGRAPH = None
    if not SRS_PATH.exists():
        raise FileNotFoundError(f"Không tìm thấy SRS: {SRS_PATH}")
    if not TEMPLATE_PATH.exists():
        raise FileNotFoundError(f"Không tìm thấy mẫu Word: {TEMPLATE_PATH}")
    metadata_rows = srs_rows("00_Tong_quan")
    metadata = metadata_rows[0] if metadata_rows else []
    doc = Document(TEMPLATE_PATH)
    clear_template_body(doc)
    style_document(doc)
    add_cover(doc, metadata)

    front_section = doc.add_section(WD_SECTION.NEW_PAGE)
    front_section.page_width = Cm(21)
    front_section.page_height = Cm(29.7)
    front_section.top_margin = Cm(2)
    front_section.bottom_margin = Cm(2.5)
    front_section.left_margin = Cm(3)
    front_section.right_margin = Cm(2)
    configure_page_number(front_section, "lowerRoman", 1)
    add_preliminary(doc, metadata)

    main_section = doc.add_section(WD_SECTION.NEW_PAGE)
    main_section.page_width = Cm(21)
    main_section.page_height = Cm(29.7)
    main_section.top_margin = Cm(2)
    main_section.bottom_margin = Cm(2.5)
    main_section.left_margin = Cm(3)
    main_section.right_margin = Cm(2)
    configure_page_number(main_section, "decimal", 1)
    REPORT_BODY_ENABLED = True
    chapter_1(doc, metadata)
    chapter_2(doc)
    chapter_3(doc)
    chapter_4(doc)
    chapter_5(doc)
    add_references_and_appendices(doc)
    if TABLE_LIST_PARAGRAPH is not None:
        TABLE_LIST_PARAGRAPH.clear()
        for index, caption in enumerate(TABLE_CAPTIONS):
            if index:
                TABLE_LIST_PARAGRAPH.add_run().add_break()
            run = TABLE_LIST_PARAGRAPH.add_run(caption)
            set_run_font(run, size=11)
    doc.core_properties.title = TITLE
    doc.core_properties.subject = "Chuyên đề tốt nghiệp 2 – TalentHub"
    doc.core_properties.author = ", ".join(name for name, _ in STUDENTS)
    doc.core_properties.keywords = "TalentHub, tuyển dụng trực tuyến, SRS, Next.js, NestJS"
    return doc


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    document = create_document()
    document.save(OUT_PATH)
    print(f"Generated report: {OUT_PATH}")
    print(f"Size: {OUT_PATH.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
