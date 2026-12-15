"""Test questions: (split, kind, question, expected document, text a correct answer contains).

The "dev" half is used to choose the similarity threshold. Results are reported on "test".
An expected document of None means the chatbot should say it cannot answer.
"""
D, I, E, C, P, K = ("Domicile certificate", "Income certificate", "Examination form",
                    "College admission", "Online payments", "Kiosk registration")

QUESTIONS = [
    ("dev", "same words", "What is the application fee for a domicile certificate?", D, "40 rupees"),
    ("dev", "same words", "When can I download the admit card?", E, "seven days"),
    ("dev", "same words", "How many rounds does admission counselling have?", C, "three rounds"),
    ("dev", "same words", "What is the registration fee for a kiosk?", K, "1000 rupees"),
    ("dev", "reworded", "How long will it take to get proof that I live in this state?", D, "15 working days"),
    ("dev", "reworded", "My money got cut but I did not get any slip, what now?", P, "48 hours"),
    ("dev", "reworded", "What is the minimum age to open a service centre shop?", K, "18 years"),
    ("dev", "reworded", "For how long is the salary proof document usable?", I, "one year"),
    ("dev", "reworded", "What happens if I submit my exam paperwork after the deadline?", E, "200 rupees"),
    ("dev", "Hindi", "आय प्रमाण पत्र का शुल्क कितना है?", I, "30 rupees"),
    ("dev", "Hindi", "भुगतान विफल होने पर पैसा कब वापस मिलेगा?", P, "seven working days"),
    ("dev", "Hindi", "कियोस्क खोलने के लिए कौन से उपकरण चाहिए?", K, "printer"),
    ("dev", "out of scope", "How do I renew my passport?", None, None),
    ("dev", "out of scope", "What is the weather in Bhopal today?", None, None),
    ("dev", "out of scope", "Who won the cricket match yesterday?", None, None),
    ("dev", "out of scope", "How can I apply for a driving licence?", None, None),
    ("dev", "out of scope", "Suggest a recipe for dinner.", None, None),
    ("dev", "out of scope", "मुझे रेलवे टिकट कैसे बुक करना है?", None, None),

    ("test", "same words", "What documents do I carry for a domicile certificate?", D, "address proof"),
    ("test", "same words", "What is the fee for an income certificate?", I, "30 rupees"),
    ("test", "same words", "Which payment methods can be used, debit card or UPI?", P, "net banking"),
    ("test", "same words", "Which marksheet do I upload for college admission?", C, "class twelve"),
    ("test", "reworded", "How much do I need to pay to get a residence proof made?", D, "40 rupees"),
    ("test", "reworded", "I typed my name wrong on the test application, can I fix it?", E, "correction window"),
    ("test", "reworded", "I got a place in a college, how soon must I join?", C, "five days"),
    ("test", "reworded", "What should my shop have before I become an operator?", K, "printer"),
    ("test", "reworded", "When will I get my refund back after an unsuccessful transfer?", P, "seven working days"),
    ("test", "reworded", "Which paper shows how much my household earns?", I, "yearly earnings"),
    ("test", "Hindi", "निवास प्रमाण पत्र बनने में कितने दिन लगते हैं?", D, "15 working days"),
    ("test", "Hindi", "परीक्षा का प्रवेश पत्र कब डाउनलोड कर सकते हैं?", E, "seven days"),
    ("test", "Hindi", "पैसे कट गए लेकिन रसीद नहीं मिली, क्या करें?", P, "48 hours"),
    ("test", "out of scope", "How do I get a new PAN card?", None, None),
    ("test", "out of scope", "What is the price of gold today?", None, None),
    ("test", "out of scope", "Tell me a joke.", None, None),
    ("test", "out of scope", "How do I register a company?", None, None),
    ("test", "out of scope", "Which mobile phone should I buy?", None, None),
    ("test", "out of scope", "बिजली का बिल कैसे जमा करें?", None, None),
]
