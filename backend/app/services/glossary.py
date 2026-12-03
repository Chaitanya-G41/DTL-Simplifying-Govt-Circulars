"""50-term plain-language glossary for Indian official and government circulars.

All non-English equivalents and plain-language mappings are marked
`review_status: "unreviewed"` until checked by a native speaker.
"""

GLOSSARY_REVIEW_STATUS = "unreviewed"

# (english_official_term, en_plain, kn_plain, hi_plain, ta_plain, te_plain)
GLOSSARY_TERMS: list[tuple[str, str, str, str, str, str]] = [
    ("applicant", "person applying", "ಅರ್ಜಿದಾರರು", "आवेदन करने वाला", "விண்ணப்பதாரர்", "దరఖాస్తుదారు"),
    ("application", "form or request", "ಅರ್ಜಿ", "आवेदन पत्र", "விண்ணப்பம்", "దరఖాస్తు"),
    ("eligibility", "who can apply", "ಯಾರು ಅರ್ಜಿ ಸಲ್ಲಿಸಬಹುದು", "पात्रता (कौन आवेदन कर सकता है)", "தகுதி (யார் விண்ணப்பிக்கலாம்)", "అర్హత (ఎవరు దరఖాస్తు చేయవచ్చు)"),
    ("eligible", "allowed to apply", "ಅರ್ಹರು", "योग्य / पात्र", "தகுதியுடையவர்", "అర్హులు"),
    ("last date", "final deadline", "ಕೊನೆಯ ದಿನಾಂಕ", "अंतिम तिथि", "கடைசி தேதி", "చివరి తేదీ"),
    ("due date", "deadline to pay or submit", "ಕೊನೆಯ ದಿನಾಂಕ", "अंतिम तारीख", "கடைசி தேதி", "చివరి తేదీ"),
    ("extension", "extra time given", "ದಿನಾಂಕ ವಿಸ್ತರಣೆ", "समय बढ़ाना", "கால நீட்டிப்பு", "గడువు పొడిగింపు"),
    ("commencement", "start date", "ಆರಂಭದ ದಿನಾಂಕ", "शुरुआत की तारीख", "தொடங்கும் தேதி", "ప్రారంభ తేదీ"),
    ("stipulated", "required by rules", "ನಿಯಮದ ಪ್ರಕಾರ ಅಗತ್ಯ", "नियम के अनुसार तय", "விதிப்படி கட்டாயம்", "నిబంధనల ప్రకారం తప్పనిసరి"),
    ("terms and conditions", "rules to follow", "ನಿಯಮಗಳು ಮತ್ತು ಶರತ್ತುಗಳು", "नियम और शर्तें", "விதிமுறைகள் மற்றும் நிபந்தனைகள்", "నియమాలు మరియు షరతులు"),
    ("enclosure / enclosed", "attached document", "ಲಗತ್ತಿಸಿದ ದಾಖಲೆ", "साथ जोड़ा गया कागज़", "இணைக்கப்பட்ட ஆவணம்", "జతచేసిన పత్రం"),
    ("mandatory", "must do / compulsory", "ಕಡ್ಡಾಯ", "अनिवार्य (ज़रूरी)", "கட்டாயம்", "తప్పనిసరి"),
    ("optional", "not compulsory", "ಐಚ್ಛಿಕ (ಕಡ್ಡಾಯವಲ್ಲ)", "वैकल्पिक (ज़रूरी नहीं)", "விருப்பத்தேர்வு", "ఐచ్ఛికం"),
    ("submission", "handing in / sending", "ಸಲ್ಲಿಸುವುದು", "जमा करना", "சமர்ப்பித்தல்", "సమర్పించడం"),
    ("verification", "checking documents", "ದಾಖಲೆ ಪರಿಶೀಲನೆ", "जांच / सत्यापन", "சரிபார்ப்பு", "పరిశీలన"),
    ("attested", "signed and stamped copy", "ದೃಢೀಕರಿಸಿದ ಪ್ರತಿ", "सत्यापित प्रति", "சான்றொப்பமிட்ட நகல்", "ధృవీకరించిన కాపీ"),
    ("self-attested", "signed by yourself", "ಸ್ವಯಂ ದೃಢೀಕರಿಸಿದ", "खुद के हस्ताक्षर वाला", "சுய சான்றொப்பமிட்ட", "స్వీయ సంతకం చేసిన"),
    ("affidavit", "sworn written statement", "ಪ್ರಮಾಣ ಪತ್ರ", "शपथ पत्र", "சத்தியப்பிரமாணம்", "అఫిడవిట్ / ప్రమాణ పత్రం"),
    ("income certificate", "proof of family income", "ಆದಾಯ ಪ್ರಮಾಣಪತ್ರ", "आय प्रमाण पत्र", "வருமானச் சான்றிதழ்", "ఆదాయ ధృవీకరణ పత్రం"),
    ("caste certificate", "proof of caste category", "ಜಾತಿ ಪ್ರಮಾಣಪತ್ರ", "जाति प्रमाण पत्र", "சாதிச் சான்றிதழ்", "కులం ధృవీకరణ పత్రం"),
    ("domicile / residence", "proof of where you live", "ವಾಸಸ್ಥಳ ಪ್ರಮಾಣಪತ್ರ", "निवास प्रमाण पत्र", "இருப்பிடச் சான்றிதழ்", "నివాస ధృవీకరణ పత్రం"),
    ("beneficiary", "person receiving the benefit", "ಫಲಾನುಭವಿ", "लाभ पाने वाला", "பயனாளி", "లబ్ధిదారు"),
    ("disbursement", "sending money out", "ಹಣ ವಿತರಣೆ", "पैसे भेजना / देना", "பணம் வழங்குதல்", "డబ్బు పంపిణీ"),
    ("subsidy", "government money help", "ಸರ್ಕಾರಿ ಸಹಾಯಧನ", "सरकारी मदद राशि", "அரசு மானியம்", "ప్రభుత్వ రాయితీ"),
    ("scholarship", "student money support", "ವಿದ್ಯಾರ್ಥಿವೇತನ", "छात्रवृत्ति", "கல்வி உதவித்தொகை", "విద్యార్థి వేతనం"),
    ("fee", "money to pay", "ಶುಲ್ಕ", "शुल्क / फीस", "கட்டணம்", "రుసుము"),
    ("penalty / fine", "extra charge for mistake or delay", "ದಂಡ", "जुर्माना", "அபராதம்", "జరిమానా"),
    ("exemption", "no need to pay or follow", "ವಿನಾಯಿತಿ", "छूट", "விலக்கு", "మినహాయింపు"),
    ("refund", "money returned", "ಹಣ ವಾಪಸ್", "पैसे वापसी", "பணம் திரும்பப் பெறுதல்", "డబ్బు వాపసు"),
    ("installment", "part payment", "ಕಂತು", "किस्त", "தவணை", "వాయిదా"),
    ("arrears", "unpaid past money", "ಬಾಕಿ ಹಣ", "बकाया राशि", "நிலுவைத் தொகை", "బకాయి మొత్తం"),
    ("grievance", "complaint", "ದೂರು", "शिकायत", "புகார்", "ఫిర్యాదు"),
    ("redressal", "solving a complaint", "ದೂರು ಪರಿಹಾರ", "शिकायत का समाधान", "புகார் தீர்வு", "ఫిర్యాదు పరిష్కారం"),
    ("acknowledgement", "receipt showing you applied", "ಸ್ವೀಕೃತಿ ರಸೀದಿ", "रसीद / पावती", "ஒப்புகைச் சீட்டு", "రసీదు"),
    ("rejection", "form not accepted", "ತಿರಸ್ಕಾರ", "आवेदन रद्द होना", "நிராகரிப்பு", "తిరస్కరణ"),
    ("disqualification", "removed from eligibility", "ಅನರ್ಹತೆ", "अयोग्य घोषित होना", "தகுதி நீக்கம்", "అనర్హత"),
    ("renewal", "extending validity", "ನವೀಕರಣ", "नवीनीकरण (फिर से चालू करना)", "புதுப்பித்தல்", "పునరుద్ధరణ"),
    ("portal", "official website", "ಅಧಿಕೃತ ವೆಬ್‌ಸೈಟ್", "सरकारी वेबसाइट", "அதிகாரப்பூர்வ இணையதளம்", "అధికారిక వెబ్‌సೈట్"),
    ("offline mode", "submit on paper in person", "ಕಚೇರಿಯಲ್ಲಿ ನೇರ ಸಲ್ಲಿಕೆ", "दफ्तर में कागज़ जमा करना", "நேரில் படிவம் சமர்ப்பித்தல்", "కార్యాలయంలో నేరుగా ఇవ్వడం"),
    ("online mode", "submit on website", "ಆನ್‌ಲೈನ್‌ನಲ್ಲಿ ಸಲ್ಲಿಕೆ", "वेबसाइट से जमा करना", "ஆன்லைனில் சமர்ப்பித்தல்", "ఆన్‌లైన్‌లో సమర్పించడం"),
    ("jurisdiction", "local office area", "ಸ್ಥಳೀಯ ಕಚೇರಿ ವ್ಯಾಪ್ತಿ", "अधिकार क्षेत्र", "அதிகார எல்லை", "స్థానిక కార్యాలయ పరిధి"),
    ("competent authority", "approved government officer", "ಅಧಿಕೃತ ಅಧಿಕಾರಿ", "सक्षम अधिकारी", "தகுதியான அதிகாரி", "అధికారిక అధికారి"),
    ("gazette / notification", "official government order", "ಸರ್ಕಾರಿ ಅಧಿಸೂಚನೆ", "सरकारी सूचना", "அரசு அறிவிக்கை", "ప్రభుత్వ ప్రకటన"),
    ("circular", "official notice", "ಸುತ್ತೋಲೆ", "सरकारी परिपत्र", "சுற்றறிக்கை", "సర్క్యులర్ / ప్రకటన"),
    ("supersession", "replaces the old rule", "ಹಳೆಯ ನಿಯಮದ ಬದಲಾಗಿ", "पुराने नियम की जगह नया", "பழைய விதிக்கு பதிலாக", "పాత నియమం స్థానంలో"),
    ("amendment", "change to an earlier rule", "ತಿದ್ದುಪಡಿ", "नियम में बदलाव", "திருத்தம்", "సవరణ"),
    ("with effect from (w.e.f.)", "starting from this date", "ಈ ದಿನಾಂಕದಿಂದ ಜಾರಿ", "इस तारीख से लागू", "இந்த தேதியிலிருந்து அமல்", "ఈ తేదీ నుండి అమలు"),
    ("in continuation of", "following an earlier notice", "ಹಿಂದಿನ ಸೂಚನೆಯ ಮುಂದುವರಿಕೆ", "पिछले आदेश के आगे", "முந்தைய அறிவிப்பின் தொடர்ச்சி", "మునుపటి ప్రకటనకు కొనసాగింపు"),
    ("nominee", "person chosen to receive benefit", "ನಾಮನಿರ್ದೇಶಿತ ವ್ಯಕ್ತಿ", "नामित व्यक्ति", "நியமனதாரர்", "నామినీ"),
    ("kYC", "identity check documents", "ಗುರುತು ದೃಢೀಕರಣ ದಾಖಲೆ", "पहचान जांच कागज़", "அடையாள சரிபார்ப்பு", "గుర్తింపు ధృవీకరణ"),
]

LANG_INDEX = {"en": 1, "kn": 2, "hi": 3, "ta": 4, "te": 5}


def format_glossary_for_prompt(language: str) -> str:
    """Return compact glossary lines for the requested target language."""
    idx = LANG_INDEX.get(language, 1)
    lines = []
    for row in GLOSSARY_TERMS:
        lines.append(f"- {row[0]} -> {row[idx]}")
    return "\n".join(lines)
