from bs4 import BeautifulSoup

# with open("attendance.html", "r", encoding="utf-8") as f:
#     soup = BeautifulSoup(f.read(), "html.parser" )

result = []
# for card in soup.select(".sat-sub"):

#     h5 = card.select_one("h5")
#     badge = h5.select_one(".sat-badge")
#     sub_type = badge.get_text(strip=True) if badge else ""
#     if badge:
#         badge.decompose()

#     subjects = h5.get_text(strip=True)
#     code = card.select_one("code").get_text(strip=True)
#     pct = card.select_one(".sat-pct").get_text(strip=True)

#     result.append({
#         "subject" : subjects,
#         "code" : code,
#         "percentage" : pct
#     })


# print(result)

with open("assignment.html" , "r", encoding="utf-8") as f :
    soup = BeautifulSoup(f.read(), "html.parser")



for i in result :
    print(i)