"""Source of the bundled sample letters.

Every letter here is made up for the demo. Names, numbers and offices' reference numbers are
fictional, and each rendered image carries a SAMPLE mark. No real person's document is used.
"""

LETTERS = [
    {
        "id": "stay-expiry",
        "label": "Stay period expiry notice",
        "office": "서울출입국·외국인청",
        "lines": [
            "체류기간 만료 예정 안내",
            "성명: NGUYEN VAN AN (가상 인물)",
            "외국인등록번호: 000000-0000000",
            "귀하의 체류기간 만료일은 2026. 12. 31. 입니다.",
            "체류기간을 연장하려면 만료일 전까지 체류기간 연장허가를 신청하여야 합니다.",
            "하이코리아(www.hikorea.go.kr)에서 방문 예약 후 관할 출입국·외국인관서를 방문하시기 바랍니다.",
            "기간 내 신청하지 않으면 범칙금 부과 또는 출국 조치 등 불이익을 받을 수 있습니다.",
            "문의: 외국인종합안내센터 ☎ 1345",
            "2026. 12. 1.",
            "서울출입국·외국인청장",
        ],
        "expected": {"doc_type": "stay_expiry", "deadline": "2026-12-31", "amount_krw": None},
    },
    {
        "id": "health-insurance",
        "label": "Health insurance bill",
        "office": "국민건강보험공단",
        "lines": [
            "건강보험료 납부 고지서 (지역가입자)",
            "성명: MARIA SANTOS (가상 인물)",
            "2026년 11월분 건강보험료는 152,790원입니다.",
            "납부기한: 2026. 12. 28. 까지 납부하시기 바랍니다.",
            "납부기한까지 납부하지 않으면 연체금이 가산됩니다.",
            "보험료를 체납하면 체류기간 연장 등 체류허가가 제한될 수 있습니다.",
            "가상계좌, 은행 창구, 편의점 또는 The건강보험 앱에서 납부할 수 있습니다.",
            "문의: 국민건강보험공단 ☎ 1577-1000",
            "2026. 12. 10.",
            "국민건강보험공단",
        ],
        "expected": {"doc_type": "health_insurance", "deadline": "2026-12-28", "amount_krw": 152790},
    },
    {
        "id": "fine-notice",
        "label": "Fine pre-notice",
        "office": "인천출입국·외국인청",
        "lines": [
            "과태료 부과 사전통지서",
            "성명: LI WEI (가상 인물)",
            "위반내용: 체류지 변경신고 의무 위반 (변경일부터 15일 이내 미신고)",
            "과태료 금액: 100,000원",
            "의견제출 기한: 2027. 1. 8. 까지 의견을 제출할 수 있습니다.",
            "의견제출 기한 내에 자진 납부하면 과태료의 20퍼센트를 감경받을 수 있습니다.",
            "기한 내 납부하지 않으면 가산금이 부과되고 체납 시 강제징수될 수 있습니다.",
            "문의: 인천출입국·외국인청 ☎ 1345",
            "2026. 12. 9.",
            "인천출입국·외국인청장",
        ],
        "expected": {"doc_type": "fine", "deadline": "2027-01-08", "amount_krw": 100000},
    },
]
