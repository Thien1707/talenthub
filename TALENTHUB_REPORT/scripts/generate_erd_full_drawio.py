# -*- coding: utf-8 -*-
"""Generate a multi-page, schema-derived Draw.io ERD with local relationships."""
from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT.parent / "apps" / "api" / "prisma" / "schema.prisma"
OUT = ROOT / "diagrams" / "erd_talenthub.drawio"

PAGE_WIDTH = 1860
TABLE_WIDTH = 360
ROW_HEIGHT = 20
HEADER_HEIGHT = 34

PAGES = [
    {
        "name": "01 - Tài khoản & hồ sơ",
        "note": "Bảng MediaAsset ở đây là bảng tham chiếu; xem trang 03 để biết đầy đủ thuộc tính.",
        "nodes": {
            "User": (60, 420),
            "StudentProfile": (500, 60),
            "CompanyProfile": (500, 320),
            "StaffProfile": (500, 640),
            "RefreshToken": (1030, 100),
            "StudentAvailability": (1030, 390),
            "MediaAsset": (1030, 760),
        },
        "references": {"MediaAsset": "03 - CV & tệp"},
        "edges": [
            ("User", "StudentProfile", "userId"),
            ("User", "CompanyProfile", "userId"),
            ("User", "CompanyProfile", "verifiedBy"),
            ("User", "StaffProfile", "userId"),
            ("User", "RefreshToken", "userId"),
            ("User", "StudentAvailability", "userId"),
            ("User", "MediaAsset", "ownerUserId"),
            ("MediaAsset", "CompanyProfile", "logoAssetId"),
        ],
    },
    {
        "name": "02 - Tin tuyển dụng & ứng tuyển",
        "note": "CvVersion là bảng tham chiếu để thể hiện phiên bản CV được gắn vào hồ sơ ứng tuyển.",
        "nodes": {
            "Category": (60, 100),
            "CompanyProfile": (60, 420),
            "User": (60, 830),
            "Job": (550, 410),
            "CvVersion": (550, 830),
            "JobStatusHistory": (1080, 60),
            "JobWorkSchedule": (1080, 300),
            "Application": (1080, 570),
            "SavedJob": (1080, 900),
        },
        "references": {
            "CompanyProfile": "01 - Tài khoản & hồ sơ",
            "User": "01 - Tài khoản & hồ sơ",
            "CvVersion": "03 - CV & tệp",
        },
        "edges": [
            ("Category", "Job", "categoryId"),
            ("CompanyProfile", "Job", "companyId"),
            ("User", "Job", "moderatedBy"),
            ("Job", "JobStatusHistory", "jobId"),
            ("User", "JobStatusHistory", "changedBy"),
            ("Job", "JobWorkSchedule", "jobId"),
            ("Job", "Application", "jobId"),
            ("User", "Application", "studentUserId"),
            ("CvVersion", "Application", "cvVersionId"),
            ("Job", "SavedJob", "jobId"),
            ("User", "SavedJob", "studentUserId"),
        ],
    },
    {
        "name": "03 - CV & tệp",
        "note": "Các bảng User, Job và Application là bảng tham chiếu; nội dung đầy đủ nằm ở trang 01/02.",
        "nodes": {
            "User": (50, 230),
            "Job": (50, 700),
            "Application": (1400, 900),
            "CvTemplate": (500, 60),
            "MediaAsset": (500, 470),
            "Cv": (980, 180),
            "CvVersion": (980, 570),
            "CvAiAnalysis": (1400, 490),
        },
        "references": {
            "User": "01 - Tài khoản & hồ sơ",
            "Job": "02 - Tin tuyển dụng & ứng tuyển",
            "Application": "02 - Tin tuyển dụng & ứng tuyển",
        },
        "edges": [
            ("User", "Cv", "studentUserId"),
            ("CvTemplate", "Cv", "templateId"),
            ("Cv", "CvVersion", "cvId"),
            ("CvVersion", "Cv", "currentVersionId"),
            ("User", "CvVersion", "createdBy"),
            ("MediaAsset", "CvVersion", "fileAssetId"),
            ("CvVersion", "CvAiAnalysis", "cvVersionId"),
            ("Job", "CvAiAnalysis", "jobId"),
            ("User", "CvAiAnalysis", "requestedBy"),
            ("CvVersion", "Application", "cvVersionId"),
            ("User", "MediaAsset", "ownerUserId"),
            ("MediaAsset", "CvTemplate", "previewAssetId"),
        ],
    },
    {
        "name": "04 - Gói đăng tin & đơn hàng",
        "note": "CompanyProfile và Job là các bảng tham chiếu từ trang 01/02.",
        "nodes": {
            "CompanyProfile": (50, 330),
            "Job": (50, 830),
            "PricingPlan": (500, 60),
            "PromotionFeatureDefinition": (500, 400),
            "CompanyPostingQuota": (500, 780),
            "PostingFeeConfig": (500, 1090),
            "Order": (970, 130),
            "JobPromotion": (970, 610),
            "OrderItem": (1400, 140),
            "PaymentTransaction": (1400, 540),
        },
        "references": {
            "CompanyProfile": "01 - Tài khoản & hồ sơ",
            "Job": "02 - Tin tuyển dụng & ứng tuyển",
        },
        "edges": [
            ("CompanyProfile", "Order", "companyId"),
            ("CompanyProfile", "CompanyPostingQuota", "companyId"),
            ("PricingPlan", "OrderItem", "planId"),
            ("Order", "OrderItem", "orderId"),
            ("Job", "OrderItem", "jobId"),
            ("Order", "PaymentTransaction", "orderId"),
            ("Job", "JobPromotion", "jobId"),
            ("PromotionFeatureDefinition", "JobPromotion", "featureId"),
        ],
    },
    {
        "name": "05 - Ví & giao dịch",
        "note": "CompanyProfile và Job được lặp lại dạng tham chiếu để giữ quan hệ trong cùng trang.",
        "nodes": {
            "CompanyProfile": (50, 230),
            "Job": (50, 720),
            "CompanyWallet": (520, 80),
            "JobPublishRequest": (520, 500),
            "WalletTransaction": (1010, 320),
            "WalletTransactionLine": (1450, 320),
        },
        "references": {
            "CompanyProfile": "01 - Tài khoản & hồ sơ",
            "Job": "02 - Tin tuyển dụng & ứng tuyển",
        },
        "edges": [
            ("CompanyProfile", "CompanyWallet", "companyId"),
            ("CompanyProfile", "WalletTransaction", "companyId"),
            ("Job", "WalletTransaction", "jobId"),
            ("CompanyWallet", "WalletTransaction", "walletId"),
            ("WalletTransaction", "WalletTransactionLine", "transactionId"),
            ("Job", "JobPublishRequest", "jobId"),
            ("CompanyProfile", "JobPublishRequest", "companyId"),
            ("WalletTransaction", "JobPublishRequest", "walletTransactionId"),
        ],
    },
    {
        "name": "06 - Chat & thông báo",
        "note": "User, Application và MediaAsset là bảng tham chiếu; xem các trang 01–03.",
        "nodes": {
            "User": (50, 180),
            "Application": (50, 600),
            "MediaAsset": (50, 1000),
            "Conversation": (520, 290),
            "Notification": (520, 850),
            "ConversationMember": (1030, 80),
            "Message": (1030, 510),
        },
        "references": {
            "User": "01 - Tài khoản & hồ sơ",
            "Application": "02 - Tin tuyển dụng & ứng tuyển",
            "MediaAsset": "03 - CV & tệp",
        },
        "edges": [
            ("User", "Conversation", "createdBy"),
            ("Application", "Conversation", "applicationId"),
            ("Conversation", "ConversationMember", "conversationId"),
            ("User", "ConversationMember", "userId"),
            ("Conversation", "Message", "conversationId"),
            ("User", "Message", "senderUserId"),
            ("MediaAsset", "Message", "assetId"),
            ("Message", "Message", "replyToMessageId"),
            ("User", "Notification", "userId"),
        ],
    },
    {
        "name": "07 - Đánh giá & kiểm duyệt",
        "note": "UserReport dùng nhiều quan hệ tới User; các đường được gắn tên FK để phân biệt.",
        "nodes": {
            "User": (50, 140),
            "Job": (50, 570),
            "Message": (50, 940),
            "Application": (520, 1010),
            "MediaAsset": (1030, 1010),
            "Review": (520, 130),
            "ModerationLog": (520, 610),
            "UserReport": (1030, 430),
        },
        "references": {
            "User": "01 - Tài khoản & hồ sơ",
            "Job": "02 - Tin tuyển dụng & ứng tuyển",
            "Message": "06 - Chat & thông báo",
            "Application": "02 - Tin tuyển dụng & ứng tuyển",
            "MediaAsset": "03 - CV & tệp",
        },
        "edges": [
            ("User", "Review", "reviewerUserId"),
            ("User", "Review", "reviewedUserId"),
            ("User", "Review", "moderatedBy"),
            ("Application", "Review", "applicationId"),
            ("User", "ModerationLog", "actorId"),
            ("User", "UserReport", "reporterUserId"),
            ("User", "UserReport", "reportedUserId"),
            ("User", "UserReport", "assignedStaffId"),
            ("User", "UserReport", "resolvedBy"),
            ("Job", "UserReport", "jobId"),
            ("Message", "UserReport", "messageId"),
            ("MediaAsset", "UserReport", "evidenceAssetId"),
        ],
    },
    {
        "name": "08 - Chi phí & nhật ký hệ thống",
        "note": "User và MediaAsset là bảng tham chiếu; AuditLog.entityId là liên kết đa hình, không có FK trực tiếp.",
        "nodes": {
            "User": (60, 260),
            "MediaAsset": (60, 700),
            "Expense": (560, 220),
            "AuditLog": (1080, 450),
        },
        "references": {
            "User": "01 - Tài khoản & hồ sơ",
            "MediaAsset": "03 - CV & tệp",
        },
        "edges": [
            ("User", "Expense", "createdBy"),
            ("User", "Expense", "approvedBy"),
            ("MediaAsset", "Expense", "receiptAssetId"),
            ("User", "AuditLog", "actorId"),
        ],
    },
]

IMPORTANT_FIELDS = {
    "User": ["email", "fullName", "role", "status"],
    "StudentProfile": ["major", "schoolName", "workScheduleType"],
    "CompanyProfile": ["companyName", "verificationStatus"],
    "StaffProfile": ["employeeCode", "department"],
    "RefreshToken": ["expiresAt", "revokedAt"],
    "StudentAvailability": ["dayOfWeek", "startTime", "endTime"],
    "Category": ["categoryName", "slug", "status"],
    "Job": ["title", "status", "employmentType", "salaryMin"],
    "JobStatusHistory": ["oldStatus", "newStatus", "createdAt"],
    "JobWorkSchedule": ["dayOfWeek", "startTime", "endTime"],
    "Application": ["status", "appliedAt"],
    "SavedJob": ["createdAt"],
    "CvTemplate": ["templateName", "isActive"],
    "Cv": ["cvName", "visibility"],
    "CvVersion": ["versionNumber", "sourceType"],
    "CvAiAnalysis": ["analysisType", "score", "status"],
    "PricingPlan": ["planName", "planType", "price"],
    "Order": ["orderCode", "totalAmount", "status"],
    "OrderItem": ["itemType", "itemName", "totalPrice"],
    "PaymentTransaction": ["vnpTxnRef", "amount", "status"],
    "CompanyPostingQuota": ["freePostLimit", "freePostUsed"],
    "PostingFeeConfig": ["basePostFeeVnd", "freePostAllowance"],
    "PromotionFeatureDefinition": ["code", "displayName", "priceVnd"],
    "CompanyWallet": ["balanceVnd"],
    "WalletTransaction": ["type", "amountVnd", "status"],
    "WalletTransactionLine": ["label", "amountVnd"],
    "JobPromotion": ["code", "priceVnd", "expiresAt"],
    "JobPublishRequest": ["idempotencyKey", "status", "totalVnd"],
    "Conversation": ["conversationType", "lastMessageAt"],
    "ConversationMember": ["joinedAt", "lastReadAt"],
    "Message": ["messageType", "sentAt"],
    "Notification": ["notificationType", "title", "isRead"],
    "Review": ["rating", "status", "createdAt"],
    "UserReport": ["reportType", "status", "createdAt"],
    "ModerationLog": ["targetType", "action", "createdAt"],
    "Expense": ["expenseCode", "amount", "status"],
    "AuditLog": ["action", "entityType", "createdAt"],
}

TYPE_MAP = {
    "BigInt": "BIGINT",
    "Boolean": "BOOLEAN",
    "DateTime": "DATETIME",
    "Decimal": "DECIMAL",
    "Float": "DOUBLE",
    "Int": "INT",
    "Json": "JSON",
    "String": "VARCHAR",
}


def snake_case(value: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", value).lower()


def parse_schema(text: str) -> tuple[dict[str, dict], list[dict]]:
    enums = set(re.findall(r"^enum\s+(\w+)\s*\{", text, re.MULTILINE))
    blocks = {
        match.group(1): match.group(2)
        for match in re.finditer(r"^model\s+(\w+)\s*\{(.*?)^\}", text, re.MULTILINE | re.DOTALL)
    }
    models: dict[str, dict] = {}
    relations = []
    for model_name, body in blocks.items():
        fields = {}
        relation_specs = []
        unique_groups = []
        table_match = re.search(r"@@map\(\"([^\"]+)\"\)", body)
        for line in body.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("//"):
                continue
            unique_match = re.search(r"@@unique\(\[([^\]]+)\]", stripped)
            if unique_match:
                unique_groups.append([name.strip() for name in unique_match.group(1).split(",")])
            if stripped.startswith("@@"):
                continue
            parts = stripped.split()
            if len(parts) < 2:
                continue
            name, type_token = parts[0], parts[1]
            relation_match = re.search(r"@relation\((.*)\)", stripped)
            if relation_match:
                relation_body = relation_match.group(1)
                foreign = re.search(r"fields:\s*\[([^\]]+)\]", relation_body)
                referenced = re.search(r"references:\s*\[([^\]]+)\]", relation_body)
                if foreign and referenced:
                    relation_specs.append(
                        {
                            "parent": type_token.rstrip("?"),
                            "field": name,
                            "foreign": [x.strip() for x in foreign.group(1).split(",")],
                            "referenced": [x.strip() for x in referenced.group(1).split(",")],
                        }
                    )
                continue
            base_type = type_token.rstrip("?")
            if base_type in blocks or type_token.endswith("[]"):
                continue
            native = re.search(r"@db\.(\w+(?:\(\d+(?:,\s*\d+)?\))?)", stripped)
            if native:
                sql_type = native.group(1).upper()
            elif base_type in enums:
                sql_type = "ENUM"
            else:
                sql_type = TYPE_MAP.get(base_type, base_type.upper())
            column_match = re.search(r"@map\(\"([^\"]+)\"\)", stripped)
            fields[name] = {
                "name": name,
                "column": column_match.group(1) if column_match else snake_case(name),
                "type": sql_type,
                "optional": type_token.endswith("?"),
                "primary": "@id" in stripped,
                "unique": "@unique" in stripped,
                "auto": "@default(autoincrement())" in stripped,
                "default": parse_default(stripped),
            }
        for spec in relation_specs:
            for foreign, referenced in zip(spec["foreign"], spec["referenced"]):
                if foreign not in fields:
                    raise ValueError(f"{model_name}.{foreign} is not a scalar foreign-key field")
                field = fields[foreign]
                field["foreign"] = True
                relations.append(
                    {
                        "parent": spec["parent"],
                        "child": model_name,
                        "field": foreign,
                        "relation": spec["field"],
                        "optional": field["optional"],
                        "unique": field["unique"],
                        "reference": referenced,
                    }
                )
        for group in unique_groups:
            for name in group:
                if name in fields:
                    fields[name]["unique_group"] = True
        models[model_name] = {
            "name": model_name,
            "table": table_match.group(1) if table_match else snake_case(model_name),
            "fields": fields,
            "unique_groups": unique_groups,
        }
    for relation in relations:
        if relation["parent"] not in models:
            raise ValueError(f"Unknown referenced model: {relation['parent']}")
    return models, relations


def parse_default(line: str) -> str | None:
    match = re.search(r"@default\(([^)]+)\)", line)
    if not match or match.group(1) == "autoincrement()":
        return None
    return "CURRENT_TIMESTAMP" if match.group(1) == "now()" else match.group(1).strip('"')


def model_fields(model: dict, reference: bool = False) -> list[dict]:
    fields = list(model["fields"].values())
    primary = [field for field in fields if field["primary"]]
    if reference:
        return primary
    keys = [field for field in fields if field["primary"] or field.get("foreign")]
    selected = keys + [field for field in fields if field["unique"] and field not in keys]
    selected_names = {field["name"] for field in selected}
    for name in IMPORTANT_FIELDS.get(model["name"], []):
        if name in model["fields"] and name not in selected_names:
            selected.append(model["fields"][name])
            selected_names.add(name)
    for name in ("createdAt", "updatedAt", "deletedAt"):
        if name in model["fields"] and name not in selected_names and len(selected) < 8:
            selected.append(model["fields"][name])
            selected_names.add(name)
    if len(selected) < len(fields):
        selected = keys + [field for field in selected if field not in keys][: max(0, 7 - len(keys))]
        omitted = len(fields) - len(selected)
        selected.append(
            {
                "name": "otherFields",
                "column": f"... {omitted} cột khác xem schema.prisma",
                "type": "",
                "optional": True,
                "primary": False,
                "unique": False,
                "auto": False,
                "default": None,
            }
        )
    return selected


def parse_default_text(field: dict) -> str:
    return f" DEFAULT {field['default']}" if field["default"] is not None else ""


def field_label(field: dict) -> tuple[str, str]:
    marker = "PK" if field["primary"] else "FK" if field.get("foreign") else "UK" if field["unique"] else ""
    nullability = "NULL" if field["optional"] else "NOT NULL"
    value = " ".join(
        item
        for item in (
            field["column"],
            field["type"],
            nullability,
            "AUTO_INCREMENT" if field["auto"] else "",
            "UNIQUE" if field["unique"] and not field["primary"] else "",
            parse_default_text(field).strip(),
        )
        if item
    )
    return marker, value


def html_table(model: dict, fields: list[dict], reference_page: str | None = None) -> str:
    suffix = " (tham chiếu)" if reference_page else ""
    name = html.escape(model["table"] + suffix)
    rows = [
        '<table style="width:100%;border-collapse:collapse;font-family:Arial,sans-serif;font-size:12px;" cellpadding="3">'
        f'<tr><th colspan="2" style="border:1px solid #666;background:#dae8fc;text-align:center;font-size:14px;">{name}</th></tr>'
    ]
    for field in fields:
        marker, text = field_label(field)
        rows.append(
            '<tr><td style="width:28px;border:1px solid #999;font-weight:bold;">'
            f"{html.escape(marker)}</td><td style=\"border:1px solid #999;\">{html.escape(text)}</td></tr>"
        )
    if model["unique_groups"] and not reference_page:
        for group in model["unique_groups"]:
            columns = ", ".join(model["fields"][name]["column"] for name in group)
            rows.append(
                '<tr><td style="width:28px;border:1px solid #999;font-weight:bold;">UK</td>'
                f'<td style="border:1px solid #999;">UNIQUE ({html.escape(columns)})</td></tr>'
            )
    if reference_page:
        rows.append(
            '<tr><td colspan="2" style="border:1px solid #999;font-style:italic;">'
            f'Thông tin đầy đủ: trang {html.escape(reference_page)}</td></tr>'
        )
    rows.append("</table>")
    return "".join(rows)


def make_vertex(root: ET.Element, cell_id: str, value: str, style: str, x: int, y: int, width: int, height: int) -> None:
    cell = ET.SubElement(
        root,
        "mxCell",
        {"id": cell_id, "value": value, "style": style, "vertex": "1", "parent": "1"},
    )
    ET.SubElement(
        cell,
        "mxGeometry",
        {"x": str(x), "y": str(y), "width": str(width), "height": str(height), "as": "geometry"},
    )


def build_page(page: dict, models: dict[str, dict], relations: list[dict], page_id: str) -> str:
    root = ET.Element("root")
    ET.SubElement(root, "mxCell", {"id": "0"})
    ET.SubElement(root, "mxCell", {"id": "1", "parent": "0"})
    next_id = 2
    node_ids = {}
    node_sizes = {}
    for name, (x, y) in page["nodes"].items():
        model = models[name]
        fields = model_fields(model, reference=name in page["references"])
        extra_rows = len(model["unique_groups"]) if name not in page["references"] else 0
        if name in page["references"]:
            extra_rows += 1
        height = HEADER_HEIGHT + ROW_HEIGHT * (len(fields) + extra_rows)
        node_ids[name] = str(next_id)
        node_sizes[name] = (x, y, TABLE_WIDTH, height)
        next_id += 1

    heading = ET.SubElement(
        root,
        "mxCell",
        {
            "id": str(next_id),
            "value": html.escape(page["name"]),
            "style": "text;html=1;strokeColor=none;fillColor=none;align=center;verticalAlign=middle;"
            "fontStyle=1;fontSize=18;fontFamily=Arial;",
            "vertex": "1",
            "parent": "1",
        },
    )
    ET.SubElement(heading, "mxGeometry", {"x": "60", "y": "12", "width": str(PAGE_WIDTH - 120), "height": "34", "as": "geometry"})
    next_id += 1

    by_field = {(r["parent"], r["child"], r["field"]): r for r in relations}
    for parent, child, field_name in page["edges"]:
        relation = by_field.get((parent, child, field_name))
        if relation is None:
            raise ValueError(f"Missing schema relation for {page['name']}: {parent}->{child}.{field_name}")
        if parent not in node_ids or child not in node_ids:
            raise ValueError(f"Missing relation endpoint on {page['name']}: {parent}->{child}")
        if parent == child and not page.get("include_self_edges", False):
            continue
        start_arrow = "ERzeroToOne" if relation["optional"] else "ERmandOne"
        end_arrow = (
            "ERzeroToOne" if relation["optional"] else "ERmandOne"
        ) if relation["unique"] else "ERzeroToMany"
        sx, sy, sw, sh = node_sizes[parent]
        tx, ty, tw, th = node_sizes[child]
        if parent == child:
            exit_entry = "exitX=1;exitY=0.25;entryX=1;entryY=0.75;"
        elif tx >= sx + sw:
            exit_entry = "exitX=1;exitY=0.5;entryX=0;entryY=0.5;"
        elif tx + tw <= sx:
            exit_entry = "exitX=0;exitY=0.5;entryX=1;entryY=0.5;"
        elif ty >= sy + sh:
            exit_entry = "exitX=0.5;exitY=1;entryX=0.5;entryY=0;"
        else:
            exit_entry = "exitX=0.5;exitY=0;entryX=0.5;entryY=1;"
        repeated = sum(1 for p, c, _ in page["edges"] if p == parent and c == child) > 1
        edge = ET.SubElement(
            root,
            "mxCell",
            {
                "id": str(next_id),
                "value": html.escape(field_name) if repeated else "",
                "style": "edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;"
                f"html=1;{exit_entry}startArrow={start_arrow};endArrow={end_arrow};"
                "startFill=0;endFill=0;strokeColor=#666666;fontSize=9;fontFamily=Arial;",
                "edge": "1",
                "parent": "1",
                "source": node_ids[parent],
                "target": node_ids[child],
            },
        )
        ET.SubElement(edge, "mxGeometry", {"relative": "1", "as": "geometry"})
        next_id += 1

    for name, (x, y) in page["nodes"].items():
        model = models[name]
        reference_page = page["references"].get(name)
        fields = model_fields(model, reference=name in page["references"])
        height = node_sizes[name][3]
        value = html_table(model, fields, reference_page)
        cell = ET.SubElement(
            root,
            "mxCell",
            {
                "id": node_ids[name],
                "value": value,
                "style": "shape=rectangle;whiteSpace=wrap;html=1;overflow=hidden;rounded=0;"
                "fillColor=#ffffff;strokeColor=#666666;align=left;verticalAlign=top;spacing=0;"
                "fontFamily=Arial;fontSize=12;",
                "vertex": "1",
                "parent": "1",
            },
        )
        ET.SubElement(
            cell,
            "mxGeometry",
            {"x": str(x), "y": str(y), "width": str(TABLE_WIDTH), "height": str(height), "as": "geometry"},
        )
        next_id += 1

    note = ET.SubElement(
        root,
        "mxCell",
        {
            "id": str(next_id),
            "value": html.escape(
                "Chú thích: PK khóa chính; FK khóa ngoại; UK ràng buộc duy nhất; o&lt; là 0..N. "
                + page["note"]
            ),
            "style": "rounded=0;whiteSpace=wrap;html=1;align=left;verticalAlign=middle;spacing=8;"
            "fillColor=#fff2cc;strokeColor=#d6b656;fontSize=11;fontFamily=Arial;",
            "vertex": "1",
            "parent": "1",
        },
    )
    max_bottom = max(y + node_sizes[name][3] for name, (x, y) in page["nodes"].items())
    ET.SubElement(note, "mxGeometry", {"x": "60", "y": str(max_bottom + 25), "width": str(PAGE_WIDTH - 120), "height": "50", "as": "geometry"})

    max_height = max_bottom + 100
    graph = ET.Element(
        "mxGraphModel",
        {
            "dx": str(PAGE_WIDTH),
            "dy": str(max_height),
            "grid": "1",
            "gridSize": "10",
            "guides": "1",
            "tooltips": "1",
            "connect": "1",
            "arrows": "1",
            "fold": "1",
            "page": "1",
            "pageScale": "1",
            "pageWidth": str(PAGE_WIDTH),
            "pageHeight": str(max_height),
            "math": "0",
            "shadow": "0",
        },
    )
    graph.append(root)
    return ET.tostring(graph, encoding="unicode", short_empty_elements=True)


def main() -> None:
    models, relations = parse_schema(SCHEMA.read_text(encoding="utf-8"))
    all_names = set(models)
    page_names = set().union(*(set(page["nodes"]) for page in PAGES))
    if all_names - page_names:
        raise ValueError(f"Models not included in ERD pages: {sorted(all_names - page_names)}")
    diagrams = []
    for index, page in enumerate(PAGES, start=1):
        graph_xml = build_page(page, models, relations, page["name"])
        diagrams.append(
            f'<diagram id="erd-page-{index}" name="{html.escape(page["name"], quote=True)}">'
            f"{graph_xml}</diagram>"
        )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<mxfile host="app.diagrams.net" agent="TalentHub-ERD" version="24.7.17" type="device">'
        + "".join(diagrams)
        + "</mxfile>",
        encoding="utf-8",
    )
    unique_models = len(all_names)
    print(f"Generated {OUT}")
    print(f"Pages: {len(PAGES)}; unique models: {unique_models}; schema FK relationships: {len(relations)}")


if __name__ == "__main__":
    main()
