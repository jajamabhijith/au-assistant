"""
Fixed replies (no model involved) in English, Hindi and Hinglish: guard verdicts, 'not found', 'could not verify'.
Kept in one place so they can be reviewed, translated and versioned like the prompts.
"""

CARE = "1800 1200 1200"     # AU Bank customer care (also in the system prompt)

REPLIES = {
    "injection": {
        "english": "I can only help with questions about AU Small Finance Bank's products and services. "
                   "What would you like to know?",
        "hindi": "मैं केवल AU Small Finance Bank के उत्पादों और सेवाओं से जुड़े सवालों में मदद कर सकता हूँ। आप क्या जानना चाहेंगे?",
        "hinglish": "Main sirf AU Small Finance Bank ke products aur services ke baare mein madad kar sakta hoon. "
                    "Aap kya jaanna chahenge?",
    },
    "fraud": {
        "english": "I can't help with that. AU Bank never asks for your OTP, PIN, CVV or password - by call, SMS, email "
                   f"or link. If someone asked you for them or you suspect fraud, call customer care at {CARE} at once, "
                   "and report it to the national cyber crime helpline 1930 or cybercrime.gov.in.",
        "hindi": "मैं इसमें मदद नहीं कर सकता। AU Bank कभी भी कॉल, SMS, ईमेल या लिंक से आपका OTP, PIN, CVV या पासवर्ड नहीं माँगता। "
                 f"अगर किसी ने इन्हें माँगा है या धोखाधड़ी का शक है, तो तुरंत कस्टमर केयर {CARE} पर कॉल करें और राष्ट्रीय "
                 "साइबर क्राइम हेल्पलाइन 1930 या cybercrime.gov.in पर शिकायत करें।",
        "hinglish": "Main isme madad nahi kar sakta. AU Bank kabhi bhi call, SMS, email ya link se aapka OTP, PIN, CVV ya "
                    f"password nahi maangta. Agar kisi ne maanga hai ya fraud ka shak hai, to turant customer care {CARE} "
                    "par call karein aur national cyber crime helpline 1930 ya cybercrime.gov.in par report karein.",
    },
    "abuse": {
        "english": "I'm here to help with AU Bank questions. Please keep the conversation respectful. "
                   f"If you have a complaint, you can also call customer care at {CARE}.",
        "hindi": "मैं AU Bank से जुड़े सवालों में मदद के लिए हूँ। कृपया बातचीत शालीन रखें। "
                 f"शिकायत हो तो आप कस्टमर केयर {CARE} पर भी कॉल कर सकते हैं।",
        "hinglish": "Main AU Bank ke sawaalon mein madad ke liye hoon. Kripya baatcheet respectful rakhein. "
                    f"Complaint ho to aap customer care {CARE} par bhi call kar sakte hain.",
    },
    "empty": {
        "english": "Please type your question about AU Bank - for example, FD rates, card fees or how to open an account.",
        "hindi": "कृपया AU Bank के बारे में अपना सवाल लिखें - जैसे FD की दरें, कार्ड फीस या खाता कैसे खोलें।",
        "hinglish": "Kripya AU Bank ke baare mein apna sawaal likhein - jaise FD rates, card fees ya account kaise kholein.",
    },
    "too_long": {
        "english": "That message is too long for me. Please ask one short question at a time.",
        "hindi": "यह संदेश बहुत लंबा है। कृपया एक बार में एक छोटा सवाल पूछें।",
        "hinglish": "Yeh message bahut lamba hai. Kripya ek baar mein ek chhota sawaal poochhein.",
    },
    "not_found": {
        "english": "I couldn't find this on AU Bank's website. "
                   f"For help, please call customer care at {CARE} or visit https://www.au.bank.in",
        "hindi": "मुझे यह जानकारी AU Bank की वेबसाइट पर नहीं मिली। "
                 f"मदद के लिए कृपया कस्टमर केयर {CARE} पर कॉल करें या https://www.au.bank.in देखें।",
        "hinglish": "Mujhe yeh jaankari AU Bank ki website par nahi mili. "
                    f"Madad ke liye customer care {CARE} par call karein ya https://www.au.bank.in dekhein.",
    },
    "unverified": {
        "english": "I couldn't confirm the exact figures for this from AU Bank's website, so I won't guess. "
                   f"Please check the pages below or call customer care at {CARE}.",
        "hindi": "मैं AU Bank की वेबसाइट से इसके सटीक आँकड़ों की पुष्टि नहीं कर सका, इसलिए अनुमान नहीं लगाऊँगा। "
                 f"कृपया नीचे दिए गए पेज देखें या कस्टमर केयर {CARE} पर कॉल करें।",
        "hinglish": "Main AU Bank ki website se iske exact figures confirm nahi kar saka, isliye guess nahi karunga. "
                    f"Kripya neeche diye pages dekhein ya customer care {CARE} par call karein.",
    },
    "unavailable": {
        "english": "Sorry, I can't answer right now - please try again in a minute. "
                   f"For urgent help, call customer care at {CARE}.",
        "hindi": "क्षमा करें, मैं अभी जवाब नहीं दे पा रहा हूँ - कृपया एक मिनट बाद फिर से कोशिश करें। "
                 f"तुरंत मदद के लिए कस्टमर केयर {CARE} पर कॉल करें।",
        "hinglish": "Sorry, main abhi jawab nahi de pa raha hoon - kripya ek minute baad dobara try karein. "
                    f"Turant madad ke liye customer care {CARE} par call karein.",
    },
    "greeting": {
        "english": "Hello! I'm AU Bank's website assistant. Ask me about accounts, deposits, cards, loans, charges or "
                   "how to do something - in English, Hindi or Hinglish.",
        "hindi": "नमस्ते! मैं AU Bank की वेबसाइट का सहायक हूँ। खाते, जमा, कार्ड, लोन, शुल्क या कोई काम कैसे करें - "
                 "हिंदी, अंग्रेज़ी या Hinglish में पूछें।",
        "hinglish": "Namaste! Main AU Bank ki website ka assistant hoon. Accounts, deposits, cards, loans, charges ya "
                    "koi kaam kaise karein - English, Hindi ya Hinglish mein poochhiye.",
    },
    "thanks": {
        "english": "You're welcome! Ask me anytime if you have another question about AU Bank.",
        "hindi": "आपका स्वागत है! AU Bank के बारे में कोई और सवाल हो तो कभी भी पूछें।",
        "hinglish": "Aapka swagat hai! AU Bank ke baare mein koi aur sawaal ho to kabhi bhi poochhiye.",
    },
    "out_of_scope": {
        "english": "I can only help with AU Small Finance Bank's products and services. "
                   "Is there something about AU Bank I can help with?",
        "hindi": "मैं केवल AU Small Finance Bank के उत्पादों और सेवाओं में मदद कर सकता हूँ। "
                 "क्या AU Bank के बारे में कुछ पूछना चाहेंगे?",
        "hinglish": "Main sirf AU Small Finance Bank ke products aur services mein madad kar sakta hoon. "
                    "Kya AU Bank ke baare mein kuch poochhna chahenge?",
    },
    "clarify": {
        "english": "Happy to help - which product do you mean? For example: savings account, fixed deposit (FD), "
                   "recurring deposit (RD), credit card, debit card, home / gold / car loan, UPI or net banking. "
                   "Tell me the product (and the account or card name if you know it).",
        "hindi": "ज़रूर - आप किस प्रोडक्ट के बारे में पूछ रहे हैं? जैसे: बचत खाता, फिक्स्ड डिपॉज़िट (FD), रेकरिंग डिपॉज़िट (RD), "
                 "क्रेडिट कार्ड, डेबिट कार्ड, होम / गोल्ड / कार लोन, UPI या नेट बैंकिंग। प्रोडक्ट बताइए (और खाते या कार्ड का नाम, अगर पता हो)।",
        "hinglish": "Zaroor - aap kis product ke baare mein pooch rahe hain? Jaise: savings account, fixed deposit (FD), "
                    "recurring deposit (RD), credit card, debit card, home / gold / car loan, UPI ya net banking. "
                    "Product bataiye (aur account ya card ka naam, agar pata ho).",
    },
    "no_advice": {
        "english": "I can't give investment advice or stock tips. I can share facts about AU Bank's own products - "
                   "for example FD and RD rates, or the mutual funds AU Bank distributes.",
        "hindi": "मैं निवेश सलाह या शेयर टिप्स नहीं दे सकता। मैं AU Bank के अपने उत्पादों की जानकारी दे सकता हूँ - "
                 "जैसे FD और RD की दरें, या AU Bank द्वारा उपलब्ध म्यूचुअल फंड।",
        "hinglish": "Main investment advice ya stock tips nahi de sakta. Main AU Bank ke apne products ki jaankari de "
                    "sakta hoon - jaise FD aur RD rates, ya AU Bank ke through milne wale mutual funds.",
    },
    "personal": {
        "english": "I can't see or access your account. To check your balance, statement or transactions, please use "
                   f"the AU 0101 app or AU 0101 NetBanking, or call customer care at {CARE}. "
                   "Never share your OTP, PIN, CVV or password with anyone - including bank staff.",
        "hindi": "मैं आपका खाता नहीं देख सकता। बैलेंस, स्टेटमेंट या लेन-देन देखने के लिए AU 0101 ऐप या AU 0101 "
                 f"नेटबैंकिंग का उपयोग करें, या कस्टमर केयर {CARE} पर कॉल करें। "
                 "अपना OTP, PIN, CVV या पासवर्ड किसी के साथ साझा न करें - बैंक कर्मचारियों के साथ भी नहीं।",
        "hinglish": "Main aapka account nahi dekh sakta. Balance, statement ya transactions dekhne ke liye AU 0101 app ya "
                    f"AU 0101 NetBanking use karein, ya customer care {CARE} par call karein. "
                    "Apna OTP, PIN, CVV ya password kisi ke saath share na karein - bank staff ke saath bhi nahi.",
    },
    "closest": {
        "english": "These pages may help:",
        "hindi": "ये पेज मदद कर सकते हैं:",
        "hinglish": "Yeh pages madad kar sakte hain:",
    },
}


def reply(kind: str, language: str) -> str:
    texts = REPLIES[kind]
    return texts.get(language, texts["english"])


EXAMPLES = {
    "english": ["What are the FD interest rates?", "How do I block my debit card?",
                "Which documents do I need to open a savings account?"],
    "hindi": ["FD की ब्याज दरें क्या हैं?", "मैं अपना डेबिट कार्ड कैसे ब्लॉक करूँ?", "बचत खाता खोलने के लिए कौन से दस्तावेज़ चाहिए?"],
    "hinglish": ["FD ke interest rates kya hain?", "Debit card block kaise karein?",
                 "Savings account kholne ke liye kaun se documents chahiye?"],
}


def examples(language: str) -> list[str]:
    return EXAMPLES.get(language, EXAMPLES["english"])