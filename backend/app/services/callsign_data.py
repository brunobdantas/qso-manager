"""Prefixes, exceptions and zones of the DXCC entities.

Generated from the Amateur Radio Country Files by Jim Reisert AD1C
(https://www.country-files.com), release of 2026-12-24, as packaged by
@ham-core/fast-dxcc 2.59.0 (MIT License). Calls that the prefix already
resolves were left out, and ITU zone 2 was added to Alaska. Do not edit by hand.
"""
from __future__ import annotations

from typing import Dict, Tuple

# DXCC number: (name, CQ zones, ITU zones)
ENTITIES: Dict[str, Tuple[str, str, str]] = {
    "1": ("Canada", "1 2 3 4 5", "2 3 4 9 75"),
    "3": ("Afghanistan", "21", "40"),
    "4": ("Agalega & St. Brandon", "39", "53"),
    "5": ("Aland Islands", "15", "18"),
    "6": ("Alaska", "1", "1 2"),
    "7": ("Albania", "15", "28"),
    "9": ("American Samoa", "32", "62"),
    "10": ("Amsterdam & St. Paul Is.", "39", "68"),
    "11": ("Andaman & Nicobar Is.", "26", "49"),
    "12": ("Anguilla", "8", "11"),
    "13": ("Antarctica", "12 13 29 30 32 38 39", "67 69 70 71 72 73 74"),
    "14": ("Armenia", "21", "29"),
    "15": ("Asiatic Russia", "16 17 18 19 23 29 36 40", "20 21 22 23 24 25 26 30 31 32 33 34 35 75"),
    "16": ("N.Z. Subantarctic Is.", "32", "60"),
    "17": ("Aves Island", "8", "11"),
    "18": ("Azerbaijan", "21", "29"),
    "20": ("Baker & Howland Islands", "31", "61"),
    "21": ("Balearic Islands", "14", "37"),
    "22": ("Palau", "27", "64"),
    "24": ("Bouvet", "38", "67"),
    "27": ("Belarus", "16", "29"),
    "29": ("Canary Islands", "33", "36"),
    "31": ("Central Kiribati", "31", "62"),
    "32": ("Ceuta and Melilla", "33", "37"),
    "33": ("Chagos Islands", "39", "41"),
    "34": ("Chatham Islands", "32", "60"),
    "35": ("Christmas Island", "29", "54"),
    "36": ("Clipperton Island", "7", "10"),
    "37": ("Cocos Island", "7", "11"),
    "38": ("Cocos (Keeling) Islands", "29", "54"),
    "40": ("Crete", "20", "28"),
    "41": ("Crozet Island", "39", "68"),
    "43": ("Desecheo Island", "8", "11"),
    "45": ("Dodecanese", "20", "28"),
    "46": ("East Malaysia", "28", "54"),
    "47": ("Easter Island", "12", "63"),
    "48": ("Eastern Kiribati", "31", "61"),
    "49": ("Equatorial Guinea", "36", "47"),
    "50": ("Mexico", "6", "10"),
    "51": ("Eritrea", "37", "48"),
    "52": ("Estonia", "15", "29"),
    "53": ("Ethiopia", "37", "48"),
    "54": ("Russia", "16 17 40", "19 20 29 30 75"),
    "56": ("Fernando de Noronha", "11", "13"),
    "60": ("Bahamas", "8", "11"),
    "61": ("Franz Josef Land", "40", "75"),
    "62": ("Barbados", "8", "11"),
    "63": ("French Guiana", "9", "12"),
    "64": ("Bermuda", "5", "11"),
    "65": ("British Virgin Islands", "8", "11"),
    "66": ("Belize", "7", "11"),
    "69": ("Cayman Islands", "8", "11"),
    "70": ("Cuba", "8", "11"),
    "71": ("Galapagos Islands", "10", "12"),
    "72": ("Dominican Republic", "8", "11"),
    "74": ("El Salvador", "7", "11"),
    "75": ("Georgia", "21", "29"),
    "76": ("Guatemala", "7", "11"),
    "77": ("Grenada", "8", "11"),
    "78": ("Haiti", "8", "11"),
    "79": ("Guadeloupe", "8", "11"),
    "80": ("Honduras", "7", "11"),
    "82": ("Jamaica", "8", "11"),
    "84": ("Martinique", "8", "11"),
    "86": ("Nicaragua", "7", "11"),
    "88": ("Panama", "7", "11"),
    "89": ("Turks and  Caicos Islands", "8", "11"),
    "90": ("Trinidad and Tobago", "9", "11"),
    "91": ("Aruba", "9", "11"),
    "94": ("Antigua and Barbuda", "8", "11"),
    "95": ("Dominica", "8", "11"),
    "96": ("Montserrat", "8", "11"),
    "97": ("St Lucia", "8", "11"),
    "98": ("St Vincent", "8", "11"),
    "99": ("Glorioso Islands", "39", "53"),
    "100": ("Argentina", "13", "14 16"),
    "103": ("Guam", "27", "64"),
    "104": ("Bolivia", "10", "12 14"),
    "105": ("Guantanamo Bay", "8", "11"),
    "106": ("Guernsey", "14", "27"),
    "107": ("Guinea", "35", "46"),
    "108": ("Brazil", "11", "12 13 15"),
    "109": ("Guinea-Bissau", "35", "46"),
    "110": ("Hawaii", "31", "61"),
    "111": ("Heard Island", "39", "68"),
    "112": ("Chile", "12", "14 16"),
    "114": ("Isle of Man", "14", "27"),
    "116": ("Colombia", "9", "12"),
    "117": ("ITU HQ", "14", "28"),
    "118": ("Jan Mayen", "40", "18"),
    "120": ("Ecuador", "10", "12"),
    "122": ("Jersey", "14", "27"),
    "123": ("Johnston Island", "31", "61"),
    "124": ("Juan de Nova & Europa", "39", "53"),
    "125": ("Juan Fernandez Islands", "12", "14"),
    "126": ("Kaliningrad", "13 15", "29"),
    "129": ("Guyana", "9", "12"),
    "130": ("Kazakhstan", "17", "30 31"),
    "131": ("Kerguelen Islands", "39", "68"),
    "132": ("Paraguay", "11", "14"),
    "133": ("Kermadec Islands", "32", "60"),
    "135": ("Kyrgyzstan", "17", "30 31"),
    "136": ("Peru", "10", "12"),
    "137": ("South Korea", "25", "44"),
    "138": ("Kure Island", "31", "61"),
    "140": ("Suriname", "9", "12"),
    "141": ("Falkland Islands", "13", "16"),
    "142": ("Lakshadweep Islands", "22", "41"),
    "143": ("Laos", "26", "49"),
    "144": ("Uruguay", "13", "14"),
    "145": ("Latvia", "15 21", "29"),
    "146": ("Lithuania", "15", "29"),
    "147": ("Lord Howe Island", "30", "60"),
    "148": ("Venezuela", "9", "12"),
    "149": ("Azores", "14", "36"),
    "150": ("Australia", "29 30", "55 58 59"),
    "152": ("Macau", "24", "44"),
    "153": ("Macquarie Island", "30", "60"),
    "157": ("Nauru", "31", "65"),
    "158": ("Vanuatu", "32", "56"),
    "159": ("Maldives", "22", "41"),
    "160": ("Tonga", "32", "62"),
    "161": ("Malpelo Island", "9", "12"),
    "162": ("New Caledonia", "32", "56"),
    "163": ("Papua New Guinea", "28", "51"),
    "165": ("Mauritius", "39", "53"),
    "166": ("Mariana Islands", "27", "64"),
    "167": ("Market Reef", "15", "18"),
    "168": ("Marshall Islands", "31", "65"),
    "169": ("Mayotte", "39", "53"),
    "170": ("New Zealand", "32 34", "60"),
    "171": ("Mellish Reef", "30", "56"),
    "172": ("Pitcairn Island", "32", "63"),
    "173": ("Micronesia", "27", "65"),
    "174": ("Midway Island", "31", "61"),
    "175": ("French Polynesia", "32", "63"),
    "176": ("Fiji", "32", "56"),
    "177": ("Minami Torishima", "27", "90"),
    "179": ("Moldova", "16", "29"),
    "180": ("Mount Athos", "20", "28"),
    "181": ("Mozambique", "37", "53"),
    "182": ("Navassa Island", "8", "11"),
    "185": ("Solomon Islands", "28", "51"),
    "187": ("Niger", "35", "46"),
    "188": ("Niue", "32", "62"),
    "189": ("Norfolk Island", "32", "60"),
    "190": ("Samoa", "32", "62"),
    "191": ("North Cook Islands", "32", "62 63"),
    "192": ("Ogasawara", "27", "45"),
    "195": ("Annobon Island", "36", "52"),
    "197": ("Palmyra & Jarvis Islands", "31", "61"),
    "199": ("Peter 1 Island", "12", "72"),
    "201": ("Pr. Edward & Marion Is.", "38", "57"),
    "202": ("Puerto Rico", "8", "11"),
    "203": ("Andorra", "14", "27"),
    "204": ("Revillagigedo", "6", "10"),
    "205": ("Ascension Island", "36", "66"),
    "206": ("Austria", "15", "28"),
    "207": ("Rodriguez Island", "39", "53"),
    "209": ("Belgium", "14", "27"),
    "211": ("Sable Island", "5", "9"),
    "212": ("Bulgaria", "20", "28"),
    "213": ("St Martin", "8", "11"),
    "214": ("Corsica", "15", "28"),
    "215": ("Cyprus", "20", "39"),
    "216": ("San Andres and Providencia", "7 8", "11"),
    "217": ("San Felix & San Ambrosio", "12", "14"),
    "219": ("Sao Tome & Principe", "36", "47"),
    "221": ("Denmark", "14", "18"),
    "222": ("Faroe Islands", "14", "18"),
    "223": ("England", "14", "27"),
    "224": ("Finland", "15", "18"),
    "225": ("Sardinia", "15", "28"),
    "227": ("France", "14", "27"),
    "230": ("Germany", "14", "28"),
    "232": ("Somalia", "37", "48"),
    "233": ("Gibraltar", "14", "37"),
    "234": ("South Cook Islands", "32", "63"),
    "235": ("South Georgia Island", "13", "73"),
    "236": ("Greece", "20", "28"),
    "237": ("Greenland", "40", "5"),
    "238": ("South Orkney Islands", "13", "73"),
    "239": ("Hungary", "15", "28"),
    "240": ("South Sandwich Islands", "13", "73"),
    "241": ("South Shetland Islands", "13", "73"),
    "242": ("Iceland", "40", "17"),
    "245": ("Ireland", "14", "27"),
    "246": ("Sov Mil Order of Malta", "15", "28"),
    "247": ("Spratly Islands", "26", "50"),
    "248": ("Italy", "15 33 40", "28 37"),
    "249": ("St Kitts and Nevis", "8", "11"),
    "250": ("St Helena Island", "36", "66"),
    "251": ("Liechtenstein", "14", "28"),
    "252": ("St. Paul Island", "5", "9"),
    "253": ("St. Peter & St. Paul", "11", "13"),
    "254": ("Luxembourg", "14", "27"),
    "256": ("Madeira Island", "33", "36"),
    "257": ("Malta", "15", "28"),
    "259": ("Svalbard", "40", "18"),
    "260": ("Monaco", "14", "27"),
    "262": ("Tajikistan", "17", "30"),
    "263": ("Netherlands", "14", "27"),
    "265": ("Northern Ireland", "14", "27"),
    "266": ("Norway", "14", "18"),
    "269": ("Poland", "15 34", "28"),
    "270": ("Tokelau Islands", "31", "62"),
    "272": ("Portugal", "14", "37"),
    "273": ("Trindade & Martim Vaz", "11", "15"),
    "274": ("Tristan da Cunha & Gough Islands", "38", "66"),
    "275": ("Romania", "20", "28"),
    "276": ("Tromelin Island", "39", "53"),
    "277": ("St Pierre & Miquelon", "5", "9"),
    "278": ("San Marino", "15", "28"),
    "279": ("Scotland", "14", "27"),
    "280": ("Turkmenistan", "17", "30"),
    "281": ("Spain", "14", "37"),
    "282": ("Tuvalu", "31", "65"),
    "283": ("UK Base Areas on Cyprus", "20", "39"),
    "284": ("Sweden", "14 40", "18"),
    "285": ("US Virgin Islands", "8", "11"),
    "286": ("Uganda", "37", "48"),
    "287": ("Switzerland", "14", "28"),
    "288": ("Ukraine", "9 15 16", "29"),
    "289": ("United Nations HQ", "5", "8"),
    "291": ("United States", "3 4 5 7", "6 7 8"),
    "292": ("Uzbekistan", "17", "30"),
    "293": ("Vietnam", "26", "49"),
    "294": ("Wales", "14", "27"),
    "295": ("Vatican City", "15", "28"),
    "296": ("Serbia", "15", "28"),
    "297": ("Wake Island", "31", "65"),
    "298": ("Wallis and Futuna Islands", "32", "62"),
    "299": ("West Malaysia", "28", "54"),
    "301": ("Western Kiribati", "31", "65"),
    "302": ("Western Sahara", "33", "46"),
    "303": ("Willis Island", "30", "55"),
    "304": ("Bahrain", "21", "39"),
    "305": ("Bangladesh", "22", "41"),
    "306": ("Bhutan", "22", "41"),
    "308": ("Costa Rica", "7", "11"),
    "309": ("Myanmar", "26", "49"),
    "312": ("Cambodia", "26", "49"),
    "315": ("Sri Lanka", "22", "41"),
    "318": ("China", "23 24 26", "33 42 43 44"),
    "321": ("Hong Kong", "24", "44"),
    "324": ("India", "22", "41"),
    "327": ("Indonesia", "28", "51 54"),
    "330": ("Iran", "21", "40"),
    "333": ("Iraq", "21", "39"),
    "336": ("Israel", "20", "39"),
    "339": ("Japan", "25", "45"),
    "342": ("Jordan", "20", "39"),
    "344": ("DPR of Korea", "25", "44"),
    "345": ("Brunei Darussalam", "28", "54"),
    "348": ("Kuwait", "21", "39"),
    "354": ("Lebanon", "20", "39"),
    "363": ("Mongolia", "23", "32 33"),
    "369": ("Nepal", "22", "42"),
    "370": ("Oman", "21", "39"),
    "372": ("Pakistan", "21", "41"),
    "375": ("Philippines", "27", "50"),
    "376": ("Qatar", "21", "39"),
    "378": ("Saudi Arabia", "21", "39"),
    "379": ("Seychelles", "39", "53"),
    "381": ("Singapore", "28", "54"),
    "382": ("Djibouti", "37", "48"),
    "384": ("Syria", "20", "39"),
    "386": ("Taiwan", "24", "44"),
    "387": ("Thailand", "26", "49"),
    "390": ("Turkey", "20", "39"),
    "391": ("United Arab Emirates", "21", "39"),
    "400": ("Algeria", "33", "37"),
    "401": ("Angola", "36", "52"),
    "402": ("Botswana", "38", "57"),
    "404": ("Burundi", "36", "52"),
    "406": ("Cameroon", "36", "47"),
    "408": ("Central African Republic", "36", "47"),
    "409": ("Cape Verde", "35", "46"),
    "410": ("Chad", "36", "47"),
    "411": ("Comoros", "39", "53"),
    "412": ("Congo", "36", "52"),
    "414": ("Congo, Dem. Republic of", "36", "52"),
    "416": ("Benin", "35", "46"),
    "420": ("Gabon", "36", "52"),
    "422": ("The Gambia", "35", "46"),
    "424": ("Ghana", "35", "46"),
    "428": ("Cote d'Ivoire", "35", "46"),
    "430": ("Kenya", "37", "48"),
    "432": ("Lesotho", "38", "57"),
    "434": ("Liberia", "35", "46"),
    "436": ("Libya", "34", "38"),
    "438": ("Madagascar", "39", "53"),
    "440": ("Malawi", "37", "53"),
    "442": ("Mali", "35", "46"),
    "444": ("Mauritania", "35", "46"),
    "446": ("Morocco", "33", "37"),
    "450": ("Nigeria", "35", "46"),
    "452": ("Zimbabwe", "38", "53"),
    "453": ("Reunion", "39", "53"),
    "454": ("Rwanda", "36", "52"),
    "456": ("Senegal", "35", "46"),
    "458": ("Sierra Leone", "35", "46"),
    "460": ("Rotuma Island", "32", "56"),
    "462": ("South Africa", "38", "57"),
    "464": ("Namibia", "38", "57"),
    "466": ("Sudan", "34", "48"),
    "468": ("Kingdom of Eswatini", "38", "57"),
    "470": ("Tanzania", "37", "53"),
    "474": ("Tunisia", "33", "37"),
    "478": ("Egypt", "34", "38"),
    "480": ("Burkina Faso", "35", "46"),
    "482": ("Zambia", "36", "53"),
    "483": ("Togo", "35", "46"),
    "489": ("Conway Reef", "32", "56"),
    "490": ("Banaba Island", "31", "65"),
    "492": ("Yemen", "21 37", "39 48"),
    "497": ("Croatia", "15", "28"),
    "499": ("Slovenia", "15", "28"),
    "501": ("Bosnia and Herzegovina", "15", "28"),
    "502": ("North Macedonia (Republic of)", "15", "28"),
    "503": ("Czech Republic", "15", "28"),
    "504": ("Slovak Republic", "15", "28"),
    "505": ("Pratas Island", "24", "44"),
    "506": ("Scarborough Reef", "27", "50"),
    "507": ("Temotu Province", "32", "51"),
    "508": ("Austral Islands", "32", "63"),
    "509": ("Marquesas Islands", "31", "63"),
    "510": ("Palestine", "20", "39"),
    "511": ("Timor - Leste", "28", "54"),
    "512": ("Chesterfield Islands", "30", "56"),
    "513": ("Ducie Island", "32", "63"),
    "514": ("Montenegro", "15", "28"),
    "515": ("Swains Island", "32", "62"),
    "516": ("St. Barthelemy", "8", "11"),
    "517": ("Curacao", "9", "11"),
    "518": ("St. Maarten", "8", "11"),
    "519": ("Saba, St Eustatius", "8", "11"),
    "520": ("Bonaire", "9", "11"),
    "521": ("Republic of South Sudan", "34", "48"),
    "522": ("Republic of Kosovo", "15", "28"),
}

PREFIXES_BY_ENTITY: Dict[str, str] = {
    "1": (
        "CF CG CH1 CH2 CI0 CI1 CI2 CJ CK CY1 CY2 CZ0 CZ1 CZ2 VA VB VC VD1 VD2 VE VF1 VF2 VG VO1 VO2 VX VY0 VY1 VY2 "
        "VY9 XJ1 XJ2 XK0 XK1 XK2 XL XM XN1 XN2 XO0 XO1 XO2"
    ),
    "3": "T6 YA",
    "4": "3B6 3B7",
    "5": "OF0 OG0 OH0 OI0",
    "6": "AL KL NL WL",
    "7": "ZA",
    "9": "AH8 KH8 NH8 WH8",
    "10": "FT0Z FT1Z FT2Z FT3Z FT4Z FT5Z FT6Z FT7Z FT8Z",
    "11": "VU4",
    "12": "VP2E",
    "13": (
        "3Y AX0 AY1Z AY2Z AY3Z AY4Z AY5Z AY6Z AY7Z AY8Z AY9Z FT0Y FT1Y FT2Y FT3Y FT4Y FT5Y FT6Y FT7Y FT8Y LU1Z LU2Z "
        "LU3Z LU4Z LU5Z LU6Z LU7Z LU8Z LU9Z RI1AN VI0 VK0 ZL5 ZM5 ZS7"
    ),
    "14": "EK",
    "15": (
        "R0 R8 R9 RA0 RA8 RA9 RC0 RC8 RC9 RD0 RD8 RD9 RE0 RE8 RE9 RF0 RF8 RF9 RG0 RG8 RG9 RI0 RI8 RI9 RJ0 RJ8 RJ9 RK0 "
        "RK8 RK9 RL0 RL8 RL9 RM0 RM8 RM9 RN0 RN8 RN9 RO0 RO8 RO9 RQ0 RQ8 RQ9 RT0 RT8 RT9 RU0 RU8 RU9 RV0 RV8 RV9 RW0 "
        "RW8 RW9 RX0 RX8 RX9 RY0 RY8 RY9 RZ0 RZ8 RZ9 U0 U8 U9 UA0 UA8 UA9 UB0 UB8 UB9 UC0 UC8 UC9 UD0 UD8 UD9 UE0 UE8 "
        "UE9 UF0 UF8 UF9 UG0 UG8 UG9 UH0 UH8 UH9 UI0 UI8 UI9"
    ),
    "16": "ZL9",
    "17": "4M0 YV0 YW0 YX0 YY0",
    "18": "4J 4K",
    "20": "AH1 KH1 NH1 WH1",
    "21": "AM6 AN6 AO6 EA6 EB6 EC6 ED6 EE6 EF6 EG6 EH6",
    "22": "T8",
    "27": "EU EV EW",
    "29": "AM8 AN8 AO8 EA8 EB8 EC8 ED8 EE8 EF8 EG8 EH8",
    "31": "T31",
    "32": "AM9 AN9 AO9 EA9 EB9 EC9 ED9 EE9 EF9 EG9 EH9",
    "33": "VQ9",
    "34": "ZL7 ZM7",
    "35": "AX9X VI9X VK9FX VK9KX VK9X VZ9X",
    "37": "TE9 TI9",
    "38": "AX9C AX9Y VI9C VI9Y VK9C VK9FC VK9KC VK9Y VK9ZY VZ9Y",
    "40": "J49 SV9 SW9 SX9 SY9 SZ9",
    "41": "FT0W FT4W FT5W FT8W",
    "43": "KP5 NP5 WP5",
    "45": "J45 SV5 SW5 SX5 SY5 SZ5",
    "46": "9M6 9M8 9W6 9W8",
    "47": "3G0 CA0 CB0 CC0 CD0 CE0 XQ0 XR0",
    "48": "T32",
    "49": "3C",
    "50": "4A 4B 4C 6D 6E 6F 6G 6H 6I 6J XA XB XC XD XE XF XG XH XI",
    "51": "E3",
    "52": "ES",
    "53": "9E 9F ET",
    "54": (
        "R R8F R8G R8X R9F R9G R9X RA8F RA8G RA8X RA9F RA9G RA9X RC8F RC8G RC8X RC9F RC9G RC9X RD8F RD8G RD8X RD9F "
        "RD9G RD9X RE8F RE8G RE8X RE9F RE9G RE9X RF8F RF8G RF8X RF9F RF9G RF9X RG8F RG8G RG8X RG9F RG9G RG9X RI8X "
        "RI9X RJ8F RJ8G RJ8X RJ9F RJ9G RJ9X RK8F RK8G RK8X RK9F RK9G RK9X RL8F RL8G RL8X RL9F RL9G RL9X RM8F RM8G "
        "RM8X RM9F RM9G RM9X RN8F RN8G RN8X RN9F RN9G RN9X RO8F RO8G RO8X RO9F RO9G RO9X RQ8F RQ8G RQ8X RQ9F RQ9G "
        "RQ9X RT8F RT8G RT8X RT9F RT9G RT9X RU8F RU8G RU8X RU9F RU9G RU9X RV8F RV8G RV8X RV9F RV9G RV9X RW8F RW8G "
        "RW8X RW9F RW9G RW9X RX8F RX8G RX8X RX9F RX9G RX9X RY8F RY8G RY8X RY9F RY9G RY9X RZ8F RZ8G RZ8X RZ9F RZ9G "
        "RZ9X U U8F U8G U8X U9F U9G U9X UA8F UA8G UA8X UA9F UA9G UA9X UB8F UB8G UB8X UB9F UB9G UB9X UC8F UC8G UC8X "
        "UC9F UC9G UC9X UD8F UD8G UD8X UD9F UD9G UD9X UE27 UE8F UE8G UE8X UE9F UE9G UE9X UF8F UF8G UF8X UF9F UF9G "
        "UF9X UG8F UG8G UG8X UG9F UG9G UG9X UH8F UH8G UH8X UH9F UH9G UH9X UI8F UI8G UI8X UI9F UI9G UI9X"
    ),
    "56": (
        "PP0F PP0R PP0ZF PP0ZR PQ0F PQ0R PQ0ZF PQ0ZR PR0F PR0R PR0ZF PR0ZR PS0F PS0R PS0ZF PS0ZR PT0F PT0R PT0ZF "
        "PT0ZR PU0F PU0R PU0ZF PU0ZR PV0F PV0R PV0ZF PV0ZR PW0F PW0R PW0ZF PW0ZR PX0F PX0R PX0ZF PX0ZR PY0F PY0R PY0Z "
        "ZV0F ZV0R ZV0ZF ZV0ZR ZW0F ZW0R ZW0ZF ZW0ZR ZX0F ZX0R ZX0ZF ZX0ZR ZY0F ZY0R ZY0Z ZZ0F ZZ0R ZZ0ZF ZZ0ZR"
    ),
    "60": "C6",
    "61": "RI1F",
    "62": "8P",
    "63": "FY",
    "64": "VP9",
    "65": "VP2V",
    "66": "V3",
    "69": "ZF",
    "70": "CL CM CO T4",
    "71": "HC8 HD8",
    "72": "HI",
    "74": "HU YS",
    "75": "4L",
    "76": "TD TG",
    "77": "J3",
    "78": "4V HH",
    "79": "FG",
    "80": "HQ HR",
    "82": "6Y",
    "84": "FM",
    "86": "H6 H7 HT YN",
    "88": "3E 3F H3 H8 H9 HO HP",
    "89": "VP5 VQ5",
    "90": "9Y 9Z",
    "91": "P4",
    "94": "V2",
    "95": "J7",
    "96": "VP2M",
    "97": "J6",
    "98": "J8",
    "99": "FT0G FT1G FT2G FT3G FT4G FT5G FT6G FT7G FT8G FT9G",
    "100": "AY AZ L1 L2 L3 L4 L5 L6 L7 L8 L9 LO LP LQ LR LS LT LU LV LW",
    "103": "AH2 KH2 NH2 WH2",
    "104": "CP",
    "105": "KG4",
    "106": "2U GP GU MP MU",
    "107": "3X",
    "108": "PP PQ PR PS PT PU PV PW PX PY ZV ZW ZX ZY ZZ",
    "109": "J5",
    "110": "AH6 AH7 KH6 KH7 NH6 NH7 WH6 WH7",
    "112": "3G CA CB CC CD CE XQ XR",
    "114": "2D GD GT MD MT",
    "116": "5J 5K HJ HK",
    "118": "JX",
    "120": "HC HD",
    "122": "2J GH GJ MH MJ",
    "123": "AH3 KH3 NH3 WH3",
    "124": "FT0E FT0J FT1E FT1J FT2E FT2J FT3E FT3J FT4E FT4J FT6E FT6J FT7E FT7J FT8E FT8J FT9E FT9J",
    "125": "3G0Z CA0Z CB0Z CC0Z CD0Z CE0I CE0Z XQ0Z XR0Z",
    "126": (
        "R2F R2K RA2 RC2F RC2K RD2F RD2K RE2F RE2K RF2F RF2K RG2F RG2K RJ2F RJ2K RK2F RK2K RL2F RL2K RM2F RM2K RN2F "
        "RN2K RO2F RO2K RQ2F RQ2K RT2F RT2K RU2F RU2K RV2F RV2K RW2F RW2K RX2F RX2K RY2F RY2K RZ2F RZ2K U2F U2K UA2 "
        "UB2 UC2 UD2 UE2 UF2 UG2 UH2 UI2"
    ),
    "129": "8R",
    "130": "UN UO UP UQ",
    "131": "FT0X FT2X FT4X FT5X FT8X",
    "132": "ZP",
    "133": "ZL8 ZM8",
    "135": "EX",
    "136": "4T OA OB OC",
    "137": "6K 6L 6M 6N D7 D8 D9 DS DT HL KL9K",
    "138": "AH7K KH7K NH7K WH7K",
    "140": "PZ",
    "141": "VP8",
    "142": "VU7",
    "143": "XW",
    "144": "CV CW CX",
    "145": "YL",
    "146": "LY",
    "147": "VK9FL",
    "148": "4M YV YW YX YY",
    "149": "CQ1 CQ8 CR1 CR2 CR8 CS4 CS8 CT8 CU",
    "150": "AX VI VJ VK VL",
    "152": "XX9",
    "157": "C2",
    "158": "YJ",
    "159": "8Q",
    "160": "A3",
    "161": "HJ0M HK0M",
    "162": "FK",
    "163": "P2",
    "165": "3B8",
    "166": "AH0 KH0 NH0 WH0",
    "167": "OJ0",
    "168": "V7",
    "169": "FH",
    "170": "ZK ZL ZL50 ZM",
    "171": "AX9M VI9M VK9M VZ9M",
    "172": "VP6",
    "173": "V6",
    "174": "AH4 KH4 NH4 WH4",
    "175": "FO",
    "176": "3D2",
    "179": "ER",
    "181": "C8 C9",
    "182": "KP1 NP1 WP1",
    "185": "H4",
    "187": "5U",
    "188": "E6",
    "189": "AX9 VI9 VK9",
    "190": "5W",
    "192": "JD1",
    "195": "3C0",
    "197": "AH5 KH5 NH5 WH5",
    "201": "ZR8 ZS8 ZT8 ZU8",
    "202": "KP3 KP4 NP3 NP4 WP3 WP4",
    "203": "C3",
    "204": "4A4 4B4 4C4 6D4 6E4 6F4 6G4 6H4 6I4 6J4 XA4 XB4 XC4 XD4 XE4 XF4 XG4 XH4 XI4",
    "205": "ZD8",
    "206": "OE",
    "207": "3B9",
    "209": "ON OO OP OQ OR OS OT",
    "211": "CY0",
    "212": "LZ",
    "213": "FS",
    "214": "TK",
    "215": "5B C4 H2 P3",
    "216": "5J0 5K0 HJ0 HK0",
    "217": "3G0X CA0X CB0X CC0X CD0X CE0X XQ0X XR0X",
    "219": "S9",
    "221": "5P 5Q OU OV OZ",
    "222": "OW OY",
    "223": "2E G M",
    "224": "OF OG OH OI OJ",
    "225": "IM0 IS0 IW0U IW0V IW0W IW0X IW0Y IW0Z",
    "227": "F HW HX HY TH TM TO TP TQ TV TX",
    "230": "DA DB DC DD DE DF DG DH DJ DK DL DM DN DO DP DQ DR",
    "232": "6O T5",
    "233": "ZB ZG",
    "234": "E5",
    "235": "VP0G",
    "236": "J4 SV SW SX SY SZ",
    "237": "OX XP",
    "239": "HA HG",
    "240": "VP0S",
    "241": "CE9 XR9",
    "242": "TF",
    "245": "EI EJ",
    "246": "1A",
    "247": "9M0 BM9S BN9S BO9S BP9S BQ9S BU9S BV9S BW9S BX9S",
    "248": "4U I",
    "249": "V4",
    "250": "ZD7",
    "251": "HB0 HE0",
    "252": "CY9",
    "253": (
        "PP0S PP0ZS PQ0S PQ0ZS PR0S PR0ZS PS0S PS0ZS PT0S PT0ZS PU0S PU0ZS PV0S PV0ZS PW0S PW0ZS PX0S PX0ZS PY0S "
        "PY0ZS ZV0S ZV0ZS ZW0S ZW0ZS ZX0S ZX0ZS ZY0S ZY0ZS ZZ0S ZZ0ZS"
    ),
    "254": "LX",
    "256": "CQ2 CQ3 CQ9 CR3 CR9 CS3 CS9 CT3 CT9",
    "257": "9H",
    "259": "JW",
    "260": "3A",
    "262": "EY",
    "263": "PA PB PC PD PE PF PG PH PI",
    "265": "2I GI GN MI MN",
    "266": "LA LB LC LD LE LF LG LH LI LJ LK LL LM LN",
    "269": "3Z HF SN SO SP SQ SR",
    "270": "ZK3",
    "272": "CQ CR CS CT",
    "273": (
        "PP0T PP0ZT PQ0T PQ0ZT PR0T PR0ZT PS0T PS0ZT PT0T PT0ZT PU0T PU0ZT PV0T PV0ZT PW0T PW0ZT PX0T PX0ZT PY0T "
        "PY0ZT ZV0T ZV0ZT ZW0T ZW0ZT ZX0T ZX0ZT ZY0T ZY0ZT ZZ0T ZZ0ZT"
    ),
    "274": "ZD9",
    "275": "YO YP YQ YR",
    "276": "FT0T FT1T FT2T FT3T FT4T FT5T FT6T FT7T FT8T FT9T",
    "277": "FP",
    "278": "T7",
    "279": "2A 2M GM GS MA MM MS",
    "280": "EZ",
    "281": "AM AN AO EA EB EC ED EE EF EG EH",
    "282": "T2",
    "283": "ZC4",
    "284": "7S 8S SA SB SC SD SE SF SG SH SI SJ SK SL SM",
    "285": "KP2 NP2 WP2",
    "286": "5X",
    "287": "HB HE",
    "288": "EM EN EO U5 UR US UT UU UV UW UX UY UZ",
    "291": "AA AB AC AD AE AF AG AI AJ AK K N W",
    "292": "UJ UK UL UM",
    "293": "3W XV",
    "294": "2W GC GW MC MW",
    "295": "HV",
    "296": "YT YU",
    "297": "AH9 KH9 NH9 WH9",
    "298": "FW TW",
    "299": "9M 9W",
    "301": "T30",
    "302": "S0",
    "303": "AX9W AX9Z VI9W VI9Z VK9FW VK9W VK9Z VZ9W",
    "304": "A9",
    "305": "S2 S3",
    "306": "A5",
    "308": "TE TI",
    "309": "XY XZ",
    "312": "XU",
    "315": "4P 4Q 4R 4S",
    "318": (
        "3H 3I 3J 3K 3L 3M 3N 3O 3P 3Q 3R 3S 3T 3U B0 B1 B2 B3 B4 B5 B6 B7 B8 B9 BA BB BC BD BE BF BG BH BI BJ BK BL "
        "BT BY BZ XS"
    ),
    "321": "VR",
    "324": "8T 8U 8V 8W 8X 8Y AT AU AV AW VT VU VV VW",
    "327": "7A 7B 7C 7D 7E 7F 7G 7H 7I 8A 8B 8C 8D 8E 8F 8G 8H 8I PK PL PM PN PO YB YC YD YE YF YG YH",
    "330": "9B 9C 9D EP EQ",
    "333": "HN0 HN1 HN2 HN3 HN4 HN5 HN6 HN7 HN8 HN9 YI",
    "336": "4X 4Z",
    "339": "7J 7K 7L 7M 7N 8J 8K 8L 8M 8N JA JE JF JG JH JI JJ JK JL JM JN JO JP JQ JR JS",
    "342": "JY",
    "344": "P5 P6 P7 P8 P9",
    "345": "V8",
    "348": "9K NLD",
    "354": "OD",
    "363": "JT JU JV",
    "369": "9N",
    "370": "A4",
    "372": "6P 6Q 6R 6S AP AQ AR AS",
    "375": "4D 4E 4F 4G 4H 4I DU DV DW DX DY DZ",
    "376": "A7",
    "378": "7Z 8Z HZ",
    "379": "S7",
    "381": "9V S6",
    "382": "J2",
    "384": "6C YK",
    "386": "BM BN BO BP BQ BU BV BW BX",
    "387": "E2 HS",
    "390": "TA TB TC YM",
    "391": "A6",
    "400": "7R 7T 7U 7V 7W 7X 7Y",
    "401": "D2 D3",
    "402": "8O A2",
    "404": "9U",
    "406": "TJ",
    "408": "TL",
    "409": "D4",
    "410": "TT",
    "411": "D6",
    "412": "TN0 TN1 TN2 TN3 TN4 TN5 TN6 TN7 TN8 TN9",
    "414": "9O 9P 9Q 9R 9S 9T",
    "416": "TY",
    "420": "TR",
    "422": "C5",
    "424": "9G",
    "428": "TU0 TU1 TU2 TU3 TU4 TU5 TU6 TU7 TU8 TU9",
    "430": "5Y 5Z",
    "432": "7P",
    "434": "5L 5M 6Z A8 D5 EL",
    "436": "5A",
    "438": "5R 5S 6X",
    "440": "7Q",
    "442": "TZ",
    "444": "5T",
    "446": "5C 5D 5E 5F 5G CN",
    "450": "5N 5O",
    "452": "Z2",
    "453": "FR",
    "454": "9X",
    "456": "6V 6W",
    "458": "9L",
    "462": "H5 S4 S8 V9 ZR ZS ZT ZU",
    "464": "V5",
    "466": "6T 6U ST",
    "468": "3DA",
    "470": "5H 5I",
    "474": "3V TS",
    "478": "6A 6B SS SU",
    "480": "XT",
    "482": "9I 9J",
    "483": "5V",
    "490": "T33",
    "492": "7O",
    "497": "9A",
    "499": "S5",
    "501": "E7",
    "502": "Z3",
    "503": "OK OL",
    "504": "OM",
    "505": "BM9P BN9P BO9P BP9P BQ9P BU9P BV9P BW9P BX9P",
    "507": "H40",
    "510": "E4",
    "511": "4W",
    "514": "4O",
    "516": "FJ",
    "517": "PJ2",
    "518": "PJ0 PJ7 PJ8",
    "519": "PJ5 PJ6",
    "520": "PJ4",
    "521": "Z8",
    "522": "Z6",
}

# Whole callsigns that do not follow their prefix.
CALLS_BY_ENTITY: Dict[str, str] = {
    "1": "4Y1CAO CY7DP VF0X VO/DL2GF VO/DL2GF/P",
    "5": "OF100FI/0",
    "6": (
        "AA0NN AA7TV AA8FY AB0IC AB0WK AB5JB AB7YB AB7YO AB8XX AB9OM AC1RU AC3DF AC5ZY AC7EV AC9IZ AC9QX AD0DK AD0FQ "
        "AD0ZL AD3BJ AD4BL AD5PT AD6GC AD7MF AD7VV AE1DJ AE4QH AE5CP AE5EX AE5FN AE5IR AE6FK AE7ES AE7KS AE7SB AF7DQ "
        "AF7FV AG5GS AG5LN AG5OF AG6PI AG7HT AG7XM AH0AH AH0H AI1L AI4SV AI7CC AI7CF AI7TS AI7YJ AJ4ZI AJ6WA AK0O "
        "AK4CM AK6DA AK6GS AK6PU AK6VK K0BER K0BHC K0ESQ K1BZD K1IEE K1KAO K1LH K1LQ K1TAQ K1TMT K2CRA K2KRG K2NPS "
        "K3JMI K3RCJ K3WJ K4DRC K4ETC K4HOE K4PSG K4RND K4WGX K4WPK K5DOW K5GEC K5HL K5OLE K5RD K5RSO K5TDN K5VOR "
        "K6ANE K6GKW K6JPB K6NYB K6SAS K7BUF K7CAP K7DN K7EJM K7HFU K7HJK K7LOP K7MVX K7OCL K7TWN K7UNX K7VRK K7WJH "
        "K7ZAP K7ZVZ K8IEL K8OUA K8VEZ K9RH K9UL K9YJW KA0SIM KA0YPV KA1NCN KA2TJZ KA2ZSD KA3FZH KA6DBB KA6PJV KA6UGT "
        "KA7GAL KA7HHF KA7HOX KA7JOR KA7PUB KA7TMU KA7TOM KA7UKN KA7VCR KA7YEY KA7ZSX KA9GYQ KB0APK KB0LOW KB0ORN "
        "KB0UGE KB0UVK KB1BED KB1CRT KB1FCX KB1IMU KB1OHI KB1PHP KB1SYV KB1UPV KB1WQL KB2FWF KB2JWV KB2SVN KB2ZME "
        "KB3JFK KB3NCR KB3VQE KB5DNT KB5HEV KB5NOW KB5UWU KB5YLG KB6DKJ KB6HJB KB6KSD KB7AMA KB7BNG KB7BUF KB7FXJ "
        "KB7IBI KB7JA KB7LJZ KB7LON KB7PHT KB7QLB KB7RWK KB7RXZ KB7SIQ KB7UBH KB7VFZ KB7WAS KB7YEC KB7YEJ KB8LJT "
        "KB8QKR KB8SBG KB8TEW KB8VYJ KB9MWG KB9RWE KB9RWJ KB9SZM KB9THD KB9YGR KC0ATI KC0CWG KC0CYR KC0EF KC0EFL "
        "KC0GDH KC0GHH KC0GLN KC0JVX KC0LLL KC0NSV KC0OKQ KC0PSZ KC0QOB KC0TK KC0TZL KC0UYK KC0VDN KC0YSW KC1DL "
        "KC1KPL KC1LVR KC1PJR KC2BYX KC2HRV KC2IA KC2KMU KC2LHD KC2OJP KC2PCV KC2PIO KC2VSR KC3DBK KC3MPG KC3NUH "
        "KC3QVN KC3UWP KC4MXQ KC4MXR KC4OPI KC4PTI KC5BNN KC5CHO KC5CZC KC5DJA KC5FTM KC5IBS KC5KIG KC5LAF KC5LKF "
        "KC5LKG KC5NHL KC5PRO KC5QPJ KC5SGK KC5THY KC5YIB KC5YOX KC5ZAA KC6FRJ KC6RJW KC6ZLZ KC7BLD KC7BUL KC7COW "
        "KC7CRS KC7DRF KC7ENM KC7FWK KC7HJM KC7HPF KC7IKE KC7IKF KC7INC KC7MIJ KC7MPY KC7MRO KC7PLJ KC7PLQ KC7RCP "
        "KC7TYT KC7UZY KC7WOA KC7YZR KC8CSD KC8DIO KC8GKK KC8JCS KC8MVW KC8VKY KC8WLB KC8WWS KC8YIV KC9GMO KC9HIK "
        "KC9IKH KC9RQZ KC9SXX KC9VLD KD0CLU KD0CZC KD0DHU KD0FJG KD0IXU KD0JJB KD0LNB KD0NSG KD0ONB KD0VAK KD0VAL "
        "KD0ZOD KD2CTE KD2DRT KD2GBT KD2GKT KD2NPD KD2SKJ KD2ZZV KD3AXV KD4EYW KD4FX KD4MEY KD4QJL KD5DNA KD5DWV "
        "KD5GAL KD5KVP KD5MQC KD5NAH KD5QPD KD5SHW KD5WEV KD5WYP KD6DLB KD6NFV KD6RVY KD6UDQ KD6YKS KD7AWK KD7BBX "
        "KD7BGP KD7CTV KD7CYC KD7DIG KD7DSZ KD7DUQ KD7FGL KD7FUL KD7HXF KD7IMM KD7IMT KD7KRK KD7MGO KD7OTW KD7PXM "
        "KD7QAR KD7RF KD7RYC KD7SIX KD7TIE KD7TOJ KD7TWB KD7UAG KD7UZB KD7VOI KD7VXE KD7WSQ KD7ZTJ KD8DDY KD8GMS "
        "KD8JOU KD8KQL KD8RMO KD8SOV KD9CVY KD9FBI KD9QKS KD9TK KE0DYM KE0GUV KE0HMK KE0KKI KE0PRX KE0RWP KE0WDR "
        "KE4DGR KE4LJD KE4MQD KE4RCO KE4YEI KE4YLG KE5APD KE5CVD KE5CVT KE5DQV KE5FOC KE5GEB KE5HHR KE5JHS KE5JTB "
        "KE5NLG KE5QDK KE5WGZ KE5ZRK KE5ZUM KE6DFY KE6DLM KE6DUJ KE6DXH KE6IPM KE6KVE KE6SYD KE6TCE KE6VUB KE7BAQ "
        "KE7EG KE7ELL KE7EOP KE7EPZ KE7FNC KE7FXM KE7GOE KE7HMJ KE7IIJ KE7KYU KE7PA KE7PXV KE7TRX KE7ZXH KE8BZA "
        "KE8CCS KE8RO KE8UML KE8WEQ KE9EMU KF0EXR KF3L KF4DFW KF4JET KF4PLR KF4TBD KF4YFD KF5CVM KF5ETW KF5FJQ KF5HFB "
        "KF5HJC KF5NDT KF5YYK KF5ZRV KF6AWG KF6BMF KF6BOV KF6EJR KF6GNM KF6ILC KF6IOT KF6LGK KF6MFK KF6QOJ KF6RMG "
        "KF6RPC KF6SHS KF6TGR KF6THP KF6UWT KF7ARC KF7CXJ KF7FLL KF7FLM KF7GCF KF7GKY KF7GTK KF7HGP KF7HGR KF7ING "
        "KF7ITN KF7KTH KF7LEX KF7LUA KF7MMO KF7MVM KF7PCJ KF7PFN KF7PFT KF7PSS KF7PUQ KF7ROC KF7UFY KF7VBO KF7WUC "
        "KF7WVE KF8ENL KF8ZB KG2IA KG4BBX KG4HZF KG4NBL/P KG4OUW KG4OXD KG4SUE KG4TJS KG4WNZ KG5COH KG5EQN KG5FTR "
        "KG5GDF KG5GTD KG5HMN KG5JQC KG5MIB KG5MIO KG5WFF KG5WFG KG6ALN KG6DTI KG6EMQ KG6HTQ KG6MBC KG6RJE KG6TAL "
        "KG6VFS KG7ARV KG7AUD KG7BFK KG7CUR KG7DJB KG7DVC KG7DVI KG7EZC KG7GJL KG7GSU KG7JVJ KG7LCR KG7LIP KG7MIK "
        "KG7OQC KG7ORS KG7OUF KG7OYE KG7PAF KG7PAH KG7SEQ KG7SRS KG7TGE KG7TLW KG7TPH KG7ZEV KH0NF KH0NG KH0RF KH2YN "
        "KH6RF KH6WI KH7BW KI4COG KI4ERC KI4FJK KI4GAG KI4GCF KI4GDI KI4NVI KI4SOM KI4YRQ KI5ELP KI5KBN KI5LTT KI5SXN "
        "KI6BGR KI6DES KI6HGW KI6WBS KI6YXZ KI6ZYO KI7COR KI7CPI KI7DUW KI7HOC KI7JRD KI7KPB KI7PZ KI7SUU KI7SWI "
        "KI8JT KJ4IAQ KJ4NPK KJ4PSV KJ4WIQ KJ4YOY KJ4ZWI KJ6DCH KJ6EHV KJ6GDW KJ6KRG KJ6NPJ KJ6RFQ KJ6ZSX KJ7AXV "
        "KJ7FOI KJ7IEZ KJ7IR KJ7IXG KJ7KMD KJ7MY KJ7OKC KJ7OLX KJ7UFK KJ7VDI KJ7VMN KK4AMV KK4BAN KK4CAS KK4CAU "
        "KK4CHH KK4CLS KK4LRE KK4QXE KK4REY KK4RYG KK4WWH KK4WWI KK6BVH KK6CAU KK6IMB KK6IQC KK6IUY KK6LL KK6NRF "
        "KK6PGV KK6PLA KK6WJY KK7EUA KK7FVU KK7GPT KK7GYU KK7GZO KK7I KK7IV KK7IVL KK7JVV KK7PAG KK7STL KK7TSX KM4AGL "
        "KM4CVQ KM4GHR KM4KWS KM4KX KM4NIC KM4OE KM4PJH KM4TJI KM4UMZ KM4UUM KM4YOL KM4ZBQ KM6EED KM6EJL KM6NOL "
        "KM6SMZ KM6YOD KM7AAZ KN4ENR KN4HGD KN4ICW KN4LJD KN4LVS KN4MGX KN4MRX KN4RXC KN6EQR KN6FPM KN6LTY KN6NAK "
        "KN6NFQ KN6OEF KN6PHX KN8IVE KO4BJA KO4DHN KO4PTO KO4VSC KO6KVZ KQ4EWC KQ4TUP KQ4UZD KR0NIK KR4CNM KR4GLN "
        "KR4KUD KR4WV KR8KEN KS4VIN KT5Z KV3X KW4GV KY7J KZ4DP KZ6HJC KZ7MFL N0GDT N0GDU N0GLI N0HJT N0HYI N0HZF "
        "N0JEN N0JOB N0SN N0SUB N0WXJ N0XKY N0XS N0ZKV N1HEN N1HUT N1IDR N1KDQ N1KTI N1NDA N1NJS N1QFE N1ROR N1TX "
        "N2CXH N2KJU N2SHO N2TJY N3QEH N4AVX N4HCJ N4HUA N4HZU N4IJB N4NAV N5AAR N5CSO N5RMJ N5UC N5UKX N5WPR N5ZDI "
        "N6BSC N6CVV N6CZU N6EMP N6JM N6MHR N6QEK N6RGP N6ZZX N7BUO N7CGC N7DKL N7ELD N7FCT N7GLP N7HER N7HQK N7IA "
        "N7LND N7MGT N7MKL N7MTG N7MVR N7QAN N7QOV N7RNG N7RVE N7UTV N7UWT N7XBY N7XEA N7XNM N7YIS N7YKY N7YQS N7ZXJ "
        "N8EX N8JKB N8KCJ N8KYW N8SUG N8XUL N8YAK N9AIG N9YD NA7CW NA7WM NC2US NC4OI NE7EK NH2GZ NH2LS NH7UO NM0H "
        "NN5H NN7C NP4FU NP4TY NW7F W0EZM W0FJN W0HPD W0MUD W0OPT W0RWS W0UZJ W0ZEE W1JM W1LYD W1TJW W1ZKA W2DLS "
        "W2KEY W2KRZ W2LUV W3ALF W3ICG W3JPN W3MKG W3REM W4AUL W4BVB W4BZB W4RSB W5ERV W5JKT W5MFH W5SPY W6DDP W6GTE "
        "W6ROW W6SMA W7CB W7CXW W7EGG W7EIK W7JMR W7ORR W7PWA W7ROS W7SGT W7WEZ W7ZWT W8LQN W8MDD W8OES W8PVZ W8TCX "
        "W9ITU W9JMC W9WLN WA0JS WA0LKT WA1EXZ WA1FVJ WA1OUS WA2BGL WA2BIW WA3LEE WA4BUD WA4RRE WA6GFS WA6TUX WA7B "
        "WA7MDS WA7MOS WA7PXH WA7USX WA7YXF WB0CMZ WB1BR WB1GZL WB1ILS WB4BBO WB5EAA WB6IIM WB7RRK WB7SFO WB7TLC "
        "WB7ULO WB8BRU WB9JZL WD4DUO WD6CET WE9H WH6CYY WH6DPL WH6GBB WH6GCO WH6IQ WH6PC WH7AK WI5GUY WJ6AA WJ8M WT5T "
        "WW4AL WX1NCC WX4ICE"
    ),
    "9": "AB9OH AF7MN KD2UVU KD8TFY KG7ITH KH0WF KH2HM KK7RSM KM4YJH KS6EL KS6FS NH0AA WH6BAR WL7BMP WZ9K",
    "11": "VU3VPX VU3VPY",
    "13": (
        "7S8AAA 8J1RF 8J1RL 8J60JARE 8T2BH 9V0A AB0KG/KC4 AT10BP AT42I AT42IND AT44I CE9/K2ARB CE9/R3CA CE9/R3RRC "
        "CE9/R7C CE9VPM D8A DH1HB/P DP0/OJ1ABOA DP0GVN DP1POL EM1/UW5EHR EM1EHR EM1HO EM1KCC EM1KGG EM1KY EM1U EM1UA "
        "EM1UC EM1UTQ HL1TJF/KC4 HL1TR/KC4 I0HCJ/KC4 I0QHM/IA0PS I0QHM/KC4 IA/IZ2QEJ IA/IZ3SUS IA0/DK5SQX IA0/DK5SXQ "
        "IA0/IZ1KHY IA0/IZ1KHY/P IA0DC IA0MZ IA0PS II0AMZS II0MZ IK7JGQ/KC4 IR0PS IZ1KHY/IA0 JG2MLI/ANT JH1TOF/ANT "
        "KC4/AB0KG KC4/FT5YK KC4/HL1TJF KC4/HL1TR KC4/I0HCJ KC4/I0QHM KC4/IK0AIH/P KC4/IK7JGQ KC4/K2ARB KC4/K6REF "
        "KC4/KB1EHE KC4/KB1IFZ KC4/KC5AEX KC4/KD4VMM KC4/KE6ZYK KC4/KK6KO KC4/KL5SE KC4/KL7RL KC4/N0NHP KC4/N2TA "
        "KC4/N3SIG KC4/NK3T KC4/R3CA KC4/R7C KC4/RW1AI KC4/UA1PAC KC4/VE0HSS KC4/W1MRQ KC4/W1WCN KC4/W3ASA KC4/W3WKO "
        "KC4/W3WKP KC4/W4OEP KC4/WA1O KC4/WA2DKJ KC4/WB9YSD KC4/WE9G KC4AAA KC4AAA/NH6ON KC4AAC KC4USA KC4USB KC4USC "
        "KC4USM KC4USN KC4USV KC5AEX/KC4 KD4VMM/KC4 KE6ZYK/KC4 KL7RL/KC4 L36Z LU/FT5YJ LU/FT5YK LU/G0HFX/Z LU1HCQ/Z "
        "LU3HRS/Z LU6ECW/Z LU8DBS/Z LU8YD/Z N0NHP/KC4 N3SIG/KC4 NK3T/KC4 OH2FFP/P OJ1ABOA OP0LE OP0OL OR3AX OR4AX "
        "OR4TN R1/AT10BP R1ANA R1ANB R1AND R1AND/AT10BP R1ANH R1ANJ R1ANL R1ANM R1ANN R1ANP R1ANR R1ANT R3CA/ANT "
        "R3CA/ANT/M R3CA/KC4 R3RRC/ANT R7C/ANT R7C/KC4 RI01ANT RI30ANT RI60ANT RI63ANT SM/OH2FFP VE0HSS/KC4 "
        "VP8/G0VZM/P VP8/MM0TJR/P VP8/SQ1SGB VP8/SQ1SGB/P VP8/UT1KY VP8/UW5EHR VP8ADE VP8BF VP8CM VP8CP VP8CPG VP8CTR "
        "VP8DFK VP8DJB VP8DKF VP8DLJ VP8DLM VP8DMH VP8DOI VP8DOU VP8DPE VP8DPJ VP8HAL VP8ROT VU/R1AND VU2JBK/AT10 "
        "VU3BPZ/P VU3BPZ/RI1 VU3LBP W1MRQ/KC4 W3ASA/KC4 W3WKO/KC4 W3WKP/KC4 W4OEP/KC4 WA1O/KC4 WA2DKJ/KC4 WB9YSD/KC4 "
        "WE9G/KC4"
    ),
    "15": (
        "R100D R100DI R100FNR R100IR R100KM R100MP R100Q R100RB R100RE R100RGA R100RU R100RW R100SR R100URC R100W "
        "R100YA R103PS R104FSB R105FSB R105SPW R105VAM R105WWS R10NRC R10RLHA/0 R10RTRS/0 R10RTRS/9 R10SOTA R110RAEM "
        "R110RP R110WG R111EK R115AN R11QRP/0 R11QRP/8 R11QRP/8/P R11QRP/9 R11UND R120I R120RAEM R120RB R120RDP "
        "R120RG R120RI R120RJ R120RL R120RN R120RQ R120RU R120RW R120RZ R120S R120T R120TM R120W R123JDR R125NSK "
        "R130EK R130RP R135TU R140TU R14CWC/0 R14CWC/8 R14CWC/9 R150AV R150C R150DMP R150L R150LA R150LB R150RP "
        "R150SU R150WS R155AP R155C R155RP R15CWC/0 R15CWC/0/QRP R15CWC/8 R15CWC/8/QRP R15CWC/9 R15UGRA R160DMP "
        "R160NA R160RP R165AP R165RP R16CAN R16FRA R16KAZ R16LEV R16SVK R16UGRA R170GS R170GS/0 R170GS/8 R1716K "
        "R1716M R1716O R1716S R175JRGO R17CWH R18CRO R18KDR/0 R18KDR/4 R18KDR/8 R18KDR/9 R18KSA R18POR R18RUS R18SWE "
        "R18UGRA R18URU R195JV R1996A R19UGRA R1LK/4 R2013CG R2013T R2013TP R2014FX R2014Y R2015AS R2015BP R2015DM "
        "R2015DS R2015EP R2015KM R2015LY R2015LY/8 R2015R R2015RR R2015RY R2015SV R2015TL R2016A R2016DR R2016KW "
        "R2017F/P R2017T R2019CG R2023BA R2024S R2026X R205NEW R207RRC R20BIS R20DFO R20EKB R20KRK R20NSK R20RCK "
        "R20RCK/0 R20RMP R20RRC/0 R20RRC/8 R20UFA R20UFO R20UGRA R21HNY R22BIA R22SKE R22SKJ R22ULM R23RRC R24RRC "
        "R25ARCK R25ARCK/0 R25ARCK/4 R25ARCK/8 R25ARCK/9 R25MSB R25WPW R26RRC R270A R270E R270SR R27CGY R27EKB R27ODR "
        "R27ODW R27OGA R27OGF R27OSN R27OUO R27UFA R280A R280B R2EC/M R2FCE/9 R300EKB R300NT R30ARCK R30EMER R30MDXC "
        "R30SIB R30STM R30ZF R310SL R325F R325TF R330RTF R330TF R34SP R350S R35AFA R35AFZ R35CZF R35EMER R35KCHS "
        "R35MCHS R35NP R375I R390I R3DMO/M R3RRC/0/MM R3XX/9 R400N R40WK R430LT R440L R44RFF R44WFF R44YETI/0 "
        "R44YETI/8 R44YETI/9 R450UFA R4FAA/8 R4FBJ/9/P R4YAZ/P R500F R500K R500L R500Z R50CQM R50JNV R50NDM R50NUR "
        "R53ICGA R53ICGB R53ICGC R53ICGF R53ICGJ R53ICGS R53ICGV R53ICGW R55EPC R55TV R5AF/P R5GA/9 R5QA/P R63RRC "
        "R65RKV R66IOTA R6XBA/9 R6XE/9 R700SSR R70ASIA R70B R70BP/0 R70LWA R70NIK R70PW R71RRC R7378TM R73EPC/P R750X "
        "R75SHK R8FF/8 R8XW/8 R9GM/8 R9GM/8/M R9XC/9 R9XD/9 R9XT/9 RA/DD7QJ RA/DF8DX RA/DK2AI RA/DK2AI/0 RA/DK2AI/M "
        "RA/DL6XK RA/EA8RM RA/EA8RM/P RA/EW1RR RA/EW2R RA/EW8ADX RA/IK0PRH RA/IK0PRH/P RA/IK5MIC RA/IK5MIC/M "
        "RA/IK5MIC/P RA/IK7YTT RA/JA8BMK RA/KE5JA RA/N3QQ RA/N6TR RA/OG2K RA/OK1DWF RA/UR5HVR RA/UR5WT RA/UR8IF "
        "RA/US5ETV RA/UT2LA RA/UT5IA RA/UY7IQ RA/VE7MID RA/YT1AD RA110RAEM RA22MX RA22QF RA25LI RA27AA RA27EK RA27OA "
        "RA27OM RA27TR RA30KR RA36GS RA36ZF RA3DS/P RA3XBN/9 RA4FCJ/9 RA4FRH/9/M RA4FSC/9 RA50VT RA60PD RA75AA RA77VV "
        "RA9FW/9 RAEM RB110RAEM RC110RAEM RC18EK RC1BM/P RC1M/M RC20AB RC20AC RC20CD RC20MX RC20OB RC20QA RC20QC "
        "RC20QF RC20TT RC25BA RC8X/9 RC9XM/8 RD110RAEM RD16CW RD17CW RD20LH RD25LI RD30KR RD30RR RG110RAEM RG5G/8 "
        "RG65KK RG65OB RG65SV RG65TO RG78ML RI18POL RJ17CW RJ17WG RJ30KR RK17CW RK4FAN/9 RK56GC RK60ANT RL19WF RL20LH "
        "RL20NY RL21NY RL22NY RL30FO RL30KR RL5G/8 RL5G/9 RL60ANT RL60YG RM17NY RM19NY RM19WF RM20CC RM20NY RM21NY "
        "RM22NY RM30DX RM30KR RM30RR RM60YG RN110RAEM RN16CW RN17CW RN1B/4 RN20NY RN21NY RN25LI RN30KR RN3GW/8 "
        "RN3GW/8/QRP RN3GW/9 RN3GW/9/QRP RN3QOP/4/M RO17CW RO19WF RO25NY RO25TN RO30KR RO30RR RP0CZA RP0L RP0LPK RP0Q "
        "RP0S RP0SXR RP0SZZ RP0UWZ RP0UZF RP0W RP0WWS RP0Y RP0Z RP0ZKD RP60P RP65MOH RP65R RP65TT RP65UMF RP66V "
        "RP67GI RP67GS RP67JH RP67KE RP67KM RP67LK RP67LL RP67MC RP67MD RP67MG RP67MP RP67NG RP67R RP67RK RP67SD "
        "RP67ST RP67SW RP67TG RP67TT RP67UF RP67V RP68BP RP68DT RP68GM RP68GR RP68GS RP68H RP68J RP68KE RP68KM RP68LK "
        "RP68LS RP68MC RP68MD RP68MP RP68MZ RP68NK RP68PK RP68R RP68RG RP68SD RP68TG RP68TK RP68TT RP68TZ RP68UF "
        "RP68V RP69CM RP69DK RP69GI RP69GP RP69GR RP69GS RP69KE RP69KM RP69LK RP69LL RP69LS RP69MC RP69MD RP69MM "
        "RP69NB RP69P RP69PW RP69R RP69SD RP69SF RP69UF RP69V RP69YN RP70AB RP70AF RP70AS RP70AY RP70AZ RP70BP RP70DG "
        "RP70DT RP70G RP70GA RP70GB RP70GI RP70GK RP70GM RP70GP RP70GR RP70GS RP70H RP70KE RP70KM RP70KV RP70LF "
        "RP70LL RP70LM RP70LS RP70MA RP70MC RP70MD RP70MP RP70NK RP70NM RP70OB RP70OF RP70OS RP70P RP70PM RP70R "
        "RP70RS RP70SA RP70SD RP70SF RP70SL RP70SU RP70TG RP70TM RP70UF RP70UH RP70UK RP70V RP70YF RP70ZF RP70ZO "
        "RP71AS RP71AZ RP71BP RP71DG RP71DT RP71GA RP71GB RP71GI RP71GK RP71GM RP71GP RP71GR RP71GS RP71H RP71KM "
        "RP71LF RP71LL RP71LT RP71MJ RP71MO RP71MP RP71OB RP71P RP71R RP71SA RP71SD RP71SF RP71TG RP71TK RP71UF RP71V "
        "RP72AB RP72AR RP72AZ RP72BP RP72DG RP72DS RP72DT RP72FI RP72GB RP72GI RP72GK RP72GM RP72GP RP72GR RP72GS "
        "RP72H RP72IM RP72KB RP72KE RP72KM RP72LL RP72MJ RP72MP RP72MS RP72NM RP72OB RP72P RP72PJ RP72R RP72SA RP72SD "
        "RP72SF RP72SL RP72TG RP72UF RP72V RP72WU RP72YF RP72ZW RP73AB RP73AR RP73AZ RP73BP RP73DG RP73DT RP73GB "
        "RP73GI RP73GK RP73GR RP73GS RP73IM RP73KM RP73KT RP73LL RP73MP RP73NZ RP73OB RP73P RP73SA RP73SD RP73SF "
        "RP73TG RP73TP RP73U RP73UF RP73V RP73WU RP73ZF RP74AB RP74AZ RP74DG RP74DT RP74GB RP74GI RP74GR RP74GS "
        "RP74IM RP74KM RP74KT RP74LL RP74MP RP74P RP74PO RP74SD RP74TG RP74U RP74UF RP74V RP75AB RP75AM RP75AZ "
        "RP75BKF RP75DG RP75DM RP75DS RP75DT RP75GB RP75GI RP75GK RP75GP RP75GS RP75IE RP75IM RP75J RP75JK RP75KE "
        "RP75KM RP75LL RP75MF RP75MGI RP75MLI RP75MMK RP75MP RP75P RP75RGA RP75SD RP75SF RP75SU RP75TG RP75TS RP75TT "
        "RP75U RP75UF RP75UR RP75V RP75VAM RP75WU RP75YE RP75YN RP76AB RP76AZ RP76DG RP76DT RP76GB RP76GI RP76GS "
        "RP76H RP76J RP76KM RP76KUF RP76MMK RP76MP RP76MVI RP76OIA RP76OSR RP76P RP76PAW RP76RGA RP76SF RP76TG RP76U "
        "RP76UF RP76UR RP76V RP76WAO RP76WU RP77AAP RP77AB RP77AZ RP77BD RP77DG RP77DT RP77GB RP77GI RP77GK RP77GS "
        "RP77H RP77J RP77KAS RP77KM RP77KR RP77LL RP77MP RP77MVI RP77NIK RP77P RP77PC RP77RGA RP77SD RP77SSD RP77TG "
        "RP77TS RP77TT RP77TZ RP77U RP77UF RP77UK RP77UR RP77V RP77WAO RP77WU RP77YT RP77ZAM RP78AAP RP78AB RP78AEG "
        "RP78AZ RP78BD RP78DG RP78DT RP78GS RP78H RP78J RP78KIW RP78KM RP78KR RP78MA RP78MC RP78MMK RP78MP RP78NIK "
        "RP78P RP78PAW RP78RGA RP78SDD RP78SF RP78SNI RP78TG RP78TOF RP78TT RP78U RP78UF RP78UR RP78V RP78YT RP78ZAM "
        "RP79AB RP79ATX RP79AZ RP79CWD RP79DG RP79DT RP79GPF RP79H RP79J RP79KM RP79KMI RP79MMK RP79MP RP79NIK RP79P "
        "RP79PPA RP79PW RP79RF RP79RGA RP79SDD RP79TG RP79TOF RP79TT RP79TVM RP79U RP79UF RP79UR RP79V RP79WU RP79YT "
        "RP79ZAM RP80AB RP80AEG RP80ANW RP80AV RP80AZ RP80CWD RP80DD RP80DG RP80DT RP80DWK RP80GAN RP80GK RP80GPF "
        "RP80GR RP80GSD RP80H RP80INF RP80J RP80KM RP80KN RP80KR RP80LP RP80MMK RP80MP RP80NIK RP80NT RP80OTD RP80P "
        "RP80PEO RP80PSH RP80RF RP80RGA RP80RS RP80SAS RP80SD RP80SDD RP80STD RP80SUF RP80TG RP80TKP RP80TOF RP80TT "
        "RP80TVM RP80U RP80UF RP80UK RP80UR RP80V RP80YT RP80ZAM RP81AB RP81AEG RP81AZ RP81BPZ RP81DG RP81DT RP81GB "
        "RP81H RP81J RP81KE RP81KM RP81MMK RP81MP RP81MTU RP81NIK RP81P RP81PEO RP81PFP RP81PW RP81RF RP81RGA RP81RS "
        "RP81SAS RP81SDD RP81STD RP81TG RP81TKP RP81TOF RP81TVM RP81U RP81UF RP81UR RP81V RP81YT RP81ZAM RP8M RP9H "
        "RP9OMP RP9OW RP9SBO RP9SBR RP9SNK RP9Y RP9YAF RP9YTZ RQ110RAEM RQ16CW RQ17CW RQ17WG RQ21NY RQ22NY RQ30DX "
        "RQ30KR RQ60YG RR110RAEM RR9O RS0B RS0F RS9O RT22CT RT22MC RT22MD RT22SA RT22TK RT22UA RT22WF RT22ZS RT25BU "
        "RT25HA RT25HK RT25KK RT25PK RT2F/4/M RT2F/9/M RT60ANT RT60RT RT65KI RT73AB RT73BR RT73CW RT73EA RT73EB "
        "RT73EL RT73FL RT73GM RT73HE RT73JH RT73KB RT73OA RT73SK RT77VV RU110RAEM RU17NY RU19NY RU20NY RU20RU RU20WC "
        "RU21RU RU22AZ RU22CR RU22LR RU22TU RU22WZ RU25NY RU27OZ RU27WB RU27WF RU27WN RU27WO RU4B/4 RV1CC/4/M RV22WB "
        "RV2FZ/9 RV30KR RV30RR RW110RAEM RW20LH RW22GO RW22MW RW22QA RW22QA/8 RW22QC RW22QC/8 RW22WG RW22WR RW30KR "
        "RW30RR RW3FS/8 RW3XX/9 RW55YG RW9FWR/9/M RW9XU/9 RX15RX RX17WG RX20NY RX21NY RX22NY RX22WN RX30DX RX3BP/9/MM "
        "RX55YG RX60YG RY22MC RY22NY RY22RZ RY30DX RY60YG RZ16WF RZ17NY RZ19NY RZ20NY RZ21NY RZ22WW RZ30DX RZ37ZF "
        "RZ38ZF RZ39ZF RZ55YG RZ60YG UA1FBP/9 UA3EDQ/0/MM UA3FQ/8 UB2FCO/8 UB2FCO/8/P UB40FSU UB5O/4/M UB8FDO/9/P "
        "UE105SBM UE10RFF/4 UE10RFF/9 UE14TS UE150C UE15UWC UE16SR UE18M UE18U UE18Z UE23RRC UE25F UE25ST UE27X UE27Z "
        "UE40CZF UE44POL UE44R/9 UE44V UE44Y/8 UE44Y/9 UE45AWT UE55AK UE55IR UE55OB UE55OM UE56S UE60QA UE60SWA "
        "UE60TDP UE64RWA UE70AAA UE70KRM/8/M UE70KRM/9 UE70KRM/9/M UE70MA UE70SL UE70SVV UE70UVV UE70UWW UE70VSV "
        "UE70Y UE73D UE73DI UE75DT UE75L UE75OJ UE75VV UE9FDA/9 UE9FDA/9/M UG4I/P"
    ),
    "21": "AM70URE/6 AO30MRB AO75IB EA3HZX/P EA3URL EA5FL/P EA5IYX/P EH90IARU/6",
    "24": "3Y/LB5SH 3Y/ZS6GCM 3Y0C 3Y0E 3Y0J 3Y0K 3Y7GIA 3Y7THA",
    "29": (
        "AM70URE/8 AN400L AN400U AN42CA AO150ITU/8 AO150U AO20EURAO/8 AO50MRG AO75IC EA7CA EG225GVJ EH90IARU/8"
    ),
    "32": "AM70URE/9 AO75MC EA7UV/P",
    "35": "VI9PEACE VK3FY/9 VK3HEX/9 VK9/SP9FIH VK9AA VK9AFP VK9AN VK9ARH VK9DS VK9EX VK9JD VK9QO VK9VKL",
    "36": "FO0/F8UFT FO0AAA TX5C TX5K TX5P TX5S",
    "38": "VK6XL/9 VK8RR/9 VK9/LB1GB VK9/OE3GEA VK9/W5EIT VK9AW VK9BSA VK9DEE VK9EC VK9FISH",
    "40": (
        "J42004/HB9IQB J42004/M0WTD J42004Q J42004ZFG SV0LB SV0LK SV0XAI SV0XAZ SV0XBJ SV0XBN SV0XBQ SV0XBR SV0XBW "
        "SX200ANK SX200BMG SX200CAF SX200CJO SX200COL SX200CVY SX200DJO SX200FBG SX200FBK SX200JI SX200KNA SX200MBH "
        "SX200QWP SX200RGI SX200RKU SX200RMU SX200RNG SY200CGZ SZ200ERK"
    ),
    "45": (
        "J42004/SP5MXZ SV0XAN SV0XCA/P SV1BJY/P SV8/OK1MBZ/P SX100SEP/5 SX200ADL SX200AZK SX200AZR SX200BYR SX200CJK "
        "SX200DKL SX200DZX SX200FRT SX200KKU SX200SKE SX65AP SX65AP/5 SZ200RDS"
    ),
    "46": (
        "9M1CSQ 9M1CSS 9M1WWA 9M1Z 9M2/G3TMA/6 9M2/PG5M/6 9M2/R6AF/6 9M25MQ 9M25MS 9M26MQ 9M26MS 9M4CAK 9M4CBP 9M4CCB "
        "9M4CHQ 9M4CJN 9M4CKR 9M4CKT 9M4CMY 9M4CPB 9M4CPT 9M4CRB 9M4CRP 9M4CSR 9M4CSS 9M4CWS 9M4GCW 9M4GKS 9M4JAY "
        "9M4JSE 9M4LHD 9M4LHM 9M4LHS 9M4LTW 9M4RSA 9M4SAB 9M4SEB 9M4SHQ 9M4SJE 9M4SJO 9M4SJQ 9M4SJS 9M4SJSA 9M4SJSB "
        "9M4SJSD 9M4SJSL 9M4SJSM 9M4SJSP 9M4SJST 9M4SJSW 9M4SJX 9M4SMO 9M4SMS 9M4SMY 9M4STA 9M4SWK 9M4WWA 9M50IARU/6 "
        "9M50IARU/8 9M50MQ 9M50MS 9M51GW 9M51SB 9M53QA 9M57MS 9M57MW 9M58MS 9M58MW 9M59MS 9M59MW 9M59SD 9M7DX "
        "9M9/7M2VPR 9M9/CCL"
    ),
    "47": "CE0ZIC",
    "50": "4C4C N5ZO/MM",
    "54": (
        "R0000O R01DTV R01DTV/1 R01DTV/3 R01DTV/4 R01DTV/6 R01DTV/7 R026NY R027NY R035C R035DX R035L R035N R035O "
        "R036DX R065A R065C R065L R065N R065O R065S R065YG R0AI/M R800AN R800ANG R800ANL R800ANN R800ANP R800ANV "
        "R800NN R800RAN R800VAN R80BRF R80DGZ R80IAS R80ORL R80OSM R80PSP R80PVB R80PWO R80RAA R80RTL R80SAA R80SEV "
        "R80SORK R80TV R80UPOL R80URAN R80WKB R80WTW R80YBR R81AWD R81BRO R850G R850PN R85AAL R85KFF R85PAR R85QMR "
        "R85RTO R85TOO R85WDW R85WTA R85ZKP R863LC R863LK R863LX R870B R870C R870G R870K R870M R870O R870T R875GE "
        "R875R R875TULA R875VU R88EPC R88WFR R89AFG R89DRA R8AIM/M R8B R8CD/P R8CZ/M R8LCX/P R8WX/P R9/UR7IMG R900BL "
        "R900DM R900DV R900OI R900RO R90BAK R90BRZ R90DNF R90DOSAAF R90IARU R90K R90KEDR R90KFF R90LPU R90NOR R90PAR "
        "R90PNR R90SOK R90UUS R90WDW R90WDWR R90WFR R90WTA R920RZ R925RZ R95DOD R95FR R95KOMI R95MAI R95NRL R95PW "
        "R95WDW R95WPD R95WTA R98KPM R99FSB R99KPM R9J/1 R9KC/8/M R9KD/9 RA07DR RA20NY RA21NY RA22KO RA22NY RA22XA "
        "RA22XF RA22XU RA27FM RA2AT RA80KEDR RA80OW RA80SP RA90FA RA90KI RA95FL RA98AE RA9J/M RC80KEDR RC80SP RC85MP "
        "RD80KF RF9C/M RG80KEDR RI0POL RI0SP RJ80SP RK80PT RK80X RK90DR RK90FA RL80KEDR RL90FA RL96WS RL97WS RM80DZ "
        "RM80RO RM80RP RM80SP RM81RP RM8A/M RM90FA RM94AE RN80KEDR RN80OW RN85AM RN85KN RN8C/M RN90FA RO80KEDR RO80OW "
        "RO80PS RO80RK RO80RO RQ80SP RQ90FA RT05RO RT80KEDR RT80NT RT85ZK RT90FA RT90PK RT90YG RT95KG RT95MS RT95NS "
        "RT9S/P RU80KEDR RU80OW RU80SB RU80TO RU90FA RU95FL RU97AE RV80KEDR RV9WB/M RW80RO RW90FA RW9W/P RW9WJ/P "
        "RY83HN RY90FA RZ90FA RZ90W/3 RZ9SZ/M UA0CID/8 UA90FA UA9CGL/9/M UA9CGL/M UE00S UE02SRM UE04YCS UE09VG UE0DX "
        "UE200TARS UE20DS UE21A UE21B UE21M UE22A UE23DKA UE23DSA UE23DZO UE23NY UE24NY UE24SU UE25AC UE25AFG UE25AQ "
        "UE25DD UE25FO UE25IK UE25KDR UE25KK UE25NY UE25R UE25RR UE25TF UE25WDW UE26DNR UE26HNY UE26NY UE26RUS "
        "UE28AFG UE28DX UE29DX UE2FA UE2KR UE2SE UE80AR UE80G UE80GS UE80HS UE80KFD UE80M UE80MA UE80ML UE80O UE80OL "
        "UE80PQ UE80RWW UE80S UE80SK UE80SKR UE80SZ UE80V UE80YG UE81M UE81ML UE81SZ UE82AWD UE82M UE82ML UE83AWD "
        "UE83M UE83ML UE85AGN UE85DRK UE85L UE85NKN UE85RO UE85WDW UE90AGN UE90FL UE90K UE90PR UE91L UE92L UE95AE "
        "UE95E UE95GA UE95K UE95ME UE95MS UE95RA UE95WS UE96ME UE96MP UE96SN UE96WS UE98PW UE98WS UE99AE UE99ME "
        "UE99PS UE99PW UU5JHR/6"
    ),
    "56": "PY0NY ZY0K",
    "61": "R1FJM UA1PBN/1",
    "63": "TO0J TO1A TO2A TO2BC TO2FY TO5BR TO5G TO5NED TO60CNES TO60CSG TO7C TO7IR TO7R TO973FY",
    "64": "VP400BO",
    "75": "R3TT/UF6V RN7G/UF6V RV3F/UF6V RX3F/UF6V UF/UA6GG/FF",
    "79": (
        "TO0MT TO10CWO TO10RR TO11A TO1Q TO1T TO1USB TO22C TO2ANT TO2AZ TO2DL TO2E TO2FG TO2HI TO2O TO2OOO TO2T TO2X "
        "TO3Z TO40R TO4D TO4R TO4T TO5BG TO5GI TO5ROM TO5S TO66R TO6A TO6D TO6S TO6T TO7ACR TO7AES TO7D TO7DSR TO7T "
        "TO8CW TO8FTDM TO8RR TO8S TO8UFT TO9RRG TO9T"
    ),
    "84": (
        "TO0O TO1BT TO1C TO1J TO1N TO1YR TO2M TO2MB TO3E TO3F TO3FM TO3GA TO3JA TO3M TO3T TO3W TO40CDXC TO4A TO4C "
        "TO4FM TO4GU TO4IPA TO4OC TO4YL TO5A TO5AA TO5GR TO5J TO5K TO5L TO5PX TO5U TO5W TO5X TO5Y TO5Z TO6ABM TO6M "
        "TO7A TO7BP TO7HAM TO7O TO7X TO8A TO8M TO8N TO8T TO8Z TO90IARU TO972A TO972M TO9A TO9R"
    ),
    "99": "FR5ZQ/G",
    "100": "LU1ZA/XA",
    "103": (
        "AB2JF AB8EW AC0FG AC7WL AE6QZ AE7CA AF6CA AH0F AH0FM AH0IM AI6ID AJ6JF AK6MO K1IWD K2QGC K5GUA K5GUM KA0RU "
        "KA1I KA4UZJ KA6BEG KB0MMR KB6IDK KB7OVT KB7PQU KC2IIT KC2OOX KD0AA KD7IRV KE2EYU KE4YSP KE6YEL KE7GMC KE7IPG "
        "KF4UFC KF5ULC KF7BMU KF7GTT KG4BKW KG5MAF KG6AGT KG6ARL KG6DX KG6FJG KG6JDX KG6JKR KG6JKT KG6TWZ KG7WX KH0DX "
        "KH0ES KH0P KH0TF KH0UM KH6HQ KH6KK KH8K KI4KKH KI4KKI KI7SSW KJ6AYQ KJ6KCJ KJ6QXR KK6GVF KK7AV KK7FAU KM4NVB "
        "KN4IAS KN4LVP KO4JB KO6JHQ N0RY N1GU N2MI N6MSK N6WBN N9PLT NH0A NH0B NH0Q NH7TL NP3EZ W0WDW W2HAO W4MIC "
        "W5LFA W6KV W7GVC W9MRE WA0OII WA3KNB WB5WB WH0AC WI3O WO7USA"
    ),
    "106": (
        "2O0FER 2Q0ARE 2Q0FER GB0HAM GB0SRK GB0U GB100RS GB19CG GB1WWA GB22GU GB2AFG GB2FG GB2GU GB2JTA GB3KCU GB4RS "
        "GB4SGG GB50GSY GB5CC GB5DD GB5IG GB5LIB GB5VAS GB70U GO8FBO GQ5WZY GQ6RWD GQ8FBO MO0FAL MO0KWD MQ0FAL MR0FAL"
    ),
    "110": (
        "AA2TT AA6OC AA7DI AA7FL AA7LE AB0JM AB3WS AB4CO AB6AP AB6WI AB7FL AB7RT AB8VQ AC1WV AC4PJ AC6IF AC9PT AD6YJ "
        "AE5AB AE7N AE7QR AG4FH AG5LT AG6QD AG7XY AH0A AH0AG AH2CC AH2CN AH8AA AH8H AI4WS AI5EA AJ0M AJ8HT AK0S AK2J "
        "AL3U AL6D AL7RQ K0BAD K0LAS K0LIH K0OUS K0RIV K1BAM K1ER K1HZM K1JHR K1OSP K1OWL K1RJ K1TOR K1VAN K2FFT K2GT "
        "K2RAS K2SHO K2SOO K4AJQ K4RAC K4RBK K4RPB K4UAI K4UHL K4XV K5HQM K5PKT K5ZAI K6AMA K6APP K6ARS K6BDN K6BHG "
        "K6BU K6DCA K6GJS K6GUY K6HI K6HNL K6KCW K6KO K6KOA K6MGD K6RHJ K6RSB K6TWG K6UCC K7AB K7ALH K7ASH K7DWJ "
        "K7FLR K7MXG K7NRJ K7RXD K7WTH K8EUT K9LX K9MEW KA0FOR KA0RGT KA0SAJ KA0VHP KA1ICJ KA1MRC KA1YJ KA2IXG KA2WXU "
        "KA3HIZ KA3TUA KA4INK KA4SBE KA6MCS KA6QOD KA6SVW KA7APU KA7BSK KA7IMO KA7RKW KA8EBL KA8KND KB0PXK KB0TBA "
        "KB0VKF KB0ZKZ KB1EUJ KB1HGW KB1PCX KB1UHL KB2DJE KB3FDP KB3IOC KB3OXU KB3PJS KB3SEV KB3UWV KB3UWW KB3VLO "
        "KB3WLK KB4NGN KB5FCV KB5HVJ KB5MTI KB5NNY KB5OWT KB5OXR KB6CNU KB6EGA KB6INB KB6LDF KB6PKF KB6QYH KB6SWL "
        "KB7AKH KB7AKQ KB7DDX KB7EA KB7G KB7HN KB7JB KB7JHB KB7LPW KB7QKJ KB7UQH KB7WUP KB8SKX KB9EHR KB9YGQ KC0HFI "
        "KC0QZS KC0RKB KC0WQU KC1DBY KC1EGP KC1EGQ KC2CLQ KC2FIY KC2GSU KC2HL KC2MIU KC2SRW KC2YL KC2ZSG KC2ZSH "
        "KC2ZSI KC3BW KC3GZT KC4HHS KC4TJB KC6HOX KC6JAE KC6MCC KC6QQI KC6REO KC6RYQ KC6SHT KC6SWR KC6YIO KC7ASJ "
        "KC7AXX KC7DUT KC7EJC KC7ELH KC7HNC KC7KAT KC7KAW KC7KBA KC7KHW KC7KJT KC7LFM KC7NZ KC7PLG KC7PSB KC7USA "
        "KC7VWU KC7YXO KC8EFI KC8EJ KC8KPX KC8UHF KC9CVX KC9EQS KC9NJG KC9SBG KD0JNO KD0OLJ KD0OXU KD0QLQ KD0QLR "
        "KD0RPD KD0VQY KD0WVZ KD0ZSP KD3FZ KD4GVR KD4GW KD4ML KD4NFW KD4QWO KD5BSK KD5HDA KD5HX KD5PIU KD5TBQ KD6APH "
        "KD6CVU KD6CWF KD6EPD KD6HYW KD6IPX KD6LRA KD6NFT KD6NVX KD6UQB KD6VTU KD7GWI KD7GWM KD7HTG KD7KFT KD7RMZ "
        "KD7SME KD7SMV KD7TZ KD7UV KD7WJM KD7ZAP KD8GVO KD8LYB KD9IAH KD9ISN KD9TEZ KE0DXZ KE0JSB KE0JTC KE0KIE "
        "KE0TCW KE0TU KE2BBI KE2CX KE4DYE KE4ZXQ KE5CGA KE5FJM KE5VQB KE6AEZ KE6AHX KE6AXN KE6AYZ KE6EDJ KE6EVL "
        "KE6EVT KE6FZD KE6JXO KE6MBX KE6OTK KE6QQ KE6RAW KE6TFR KE6TIX KE6TKQ KE7AVG KE7DET KE7ELS KE7FJA KE7FSK "
        "KE7HEW KE7HKK KE7IZS KE7JTX KE7KRQ KE7LWN KE7MW KE7PEQ KE7QML KE7RCT KE7SWC KE7UAJ KE7UAU KE7UV KE7UW KE8LGD "
        "KE8QB KF0FMQ KF4DUN KF4FQR KF4IBW KF4JLZ KF4OOB KF4SGA KF4UJC KF4URD KF4VHS KF5AHW KF5JC KF5JFX KF5MXM "
        "KF5MXP KF5QMN KF5VYL KF6AST KF6BS KF6FDG KF6IVV KF6LWN KF6LYU KF6MQT KF6OHL KF6OSA KF6PHC KF6PJ KF6PQE "
        "KF6QZD KF6RLP KF6YYH KF6YZR KF6ZAL KF6ZVS KF7CNO KF7GNP KF7LRS KF7OJR KF7OUJ KF7QVM KF7SEE KF7TFO KF7VUK "
        "KG0XR KG4CAN KG4FJB KG4JKJ KG4MGL KG4SGC KG4SGV KG4TML KG4TZD KG5CH KG5CNO KG5DVX KG5GBZ KG5HMM KG6CJA "
        "KG6CJK KG6DV KG6EZW KG6HFK KG6HRX KG6HWF KG6IER KG6IGY KG6JJP KG6JSH KG6LFX KG6MLA KG6MZJ KG6NNF KG6NQI "
        "KG6OOB KG6RIJ KG6RJI KG6SC KG6TFI KG6WZD KG6ZRY KG7ART KG7AYU KG7CJI KG7EUP KG7IAL KG7JHH KG7JSU KG7KDP "
        "KG7TSD KG7VWF KG7WCF KG7ZJM KG9MDR KH0AI KH0B KH0HL KH0WJ KH2DC KH2MD KH2TD KH2TE KH2YI KH3AE KH3AF KH8DN "
        "KH8Z KI4CAU KI4HCZ KI4YAF KI4YOG KI5JLV KI5VWE KI5YDR KI6AMI KI6AMJ KI6BGQ KI6CRL KI6DVJ KI6EFY KI6FTE "
        "KI6HBZ KI6JEC KI6KWD KI6LPT KI6NOC KI6QDQ KI6QQJ KI6SNP KI6VYB KI6WOJ KI6ZRV KI7AUZ KI7EZG KI7FUT KI7NAU "
        "KI7OS KI7QZQ KI7ZTQ KJ4BHO KJ4EYV KJ4KND KJ4WOI KJ5APB KJ5APX KJ6CAV KJ6CKZ KJ6COM KJ6CPN KJ6CQT KJ6FDF "
        "KJ6FIP KJ6GYD KJ6LAW KJ6LAX KJ6LBI KJ6LVS KJ6MQL KJ6MSJ KJ6NCW KJ6NIA KJ6NIB KJ6NZH KJ6PEH KJ6PSY KJ6QQT "
        "KJ6RGW KJ6SGY KJ6THQ KJ6THS KJ6TJZ KJ6WIE KJ7BT KJ7CVV KJ7EH KJ7UOI KJ7ZCW KK4EEC KK4EGT KK4KPX KK4KXS "
        "KK4PEQ KK4QAX KK4RNF KK6CSE KK6DIT KK6DWS KK6EJ KK6GM KK6GRC KK6MPH KK6MZE KK6OMX KK6PGA KK6PSW KK6RM KK6VJN "
        "KK6VYF KK6YBW KK6ZQ KK6ZZE KK7EDB KK7OMR KK7OSD KK7WR KL0AE KL0TK KL3FN KL4OM KL7PN KL7TN/P KL7XT KM4HKQ "
        "KM4IP KM6AW KM6FSE KM6HPE KM6IK KM6NFS KM6RJA KM6RWE KM6SAB KM6UVP KM6WZ KM7BKK KM7BNX KM7FTJ KM7INS KN3VER "
        "KN4FTF KN4KYO KN4MTF KN6BE KN6CID KN6DNF KN6KCA KN6NAH KN6QVA KN6ZU KO4BNK KO4LCM KO4LNN KO4V KO6KW KO6QT "
        "KQ6CD KQ6M KR1LLR KR3BLK KT4GL KW4JC KW6CR KX6RTG KY1I KZ6VT N0CAN N0FIX N0KXY N0PJV N0SEX N0VYO N0ZSJ N1CBF "
        "N1CFD N1TLE N1VOP N1YLH N2EOW N2HNQ N2LTL N2RWX N3BQY N3DJT N3FUR N3GWR N3HQW N3QIP N3RWD N3VDM N3ZFY N4BER "
        "N4ERA N4ZSU N5IWF N5JKJ N5MRJ N6ABW N6AZU N6DXW N6EQZ N6GOZ N6HP N6IKX N6KB N6LTM N6LZL N6OM N6PJQ N6QBK "
        "N6URO N6UXN N6UYY N6VHF N6XLB N6ZAB N7AK N7AMY N7BLC N7BMD N7JRO N7KZB N7NYY N7OBR N7ODC N7WAP N7WBX N7WLR "
        "N8DSW N8KGB N8USA N8UXC N8YCF N9GFL N9PPF N9SBL ND1A NE7SO NH2CC NH2CD NH2CF NH2CQ NH2CR NH2HF NH2HR NH2HS "
        "NH2HU NH2IB NH2IC NH2ID NH2IF NH2II NH2IJ NH2IN NH2IO NH2IY NH2JO NH2JY NH2KF NH2KH NH2KZ NH2YL NI1J NJ8P "
        "NL7UW NM7TS NO0H NR0G NT0DA NT4AA NV2T NZ2F W0OHO W0UNX W1GDM W1JJS W1NGR W1ZWC W2DK W2UNS W3OGG W4YQS W5CHT "
        "W5FJG W6AKL W6CWJ W6DSD W6GKL W6KCH W6KEV W6KIT W6KPI W6MQB W6QPV W6ROM W6RZY W6SHH W6SPO W6TDX W6UNX W7EHP "
        "W7NVQ W7PYZ W7RCR W7TEN W7UEA W7WKS W8AYD W8EBR WA0CMY WA0FUR WA0NHD WA0TFB WA1NDW WA2AUI WA3ZEM WA3ZLB "
        "WA6AW WA6CZL WA6ECX WA6IIQ WA6JDA WA6JJQ WA6QDQ WA7ESE WA7HEO WA7TFE WA7WSU WA7ZK WA8HEB WA8JQP WB0RUA "
        "WB0TZQ WB1HAL WB2AHM WB2CAT WB2SQW WB4JTT WB4MNF WB5ZDH WB5ZOV WB6CVJ WB6HUG WB6PIO WB6PJT WB6VBM WB7N "
        "WB7TSO WD0FTF WD4MLF WD8LIB WD8OBO WF1A WF6K WG1A WH2Y WH7K WK1K WL7CKD WL7CSW WV0Z WV6K WW2ECV WW7CC WX0H "
        "WY3B WY6F"
    ),
    "111": "VK0/K2ARB VK0EK VK0LD",
    "112": "CE9/PA3EXX CE9/PA3EXX/P CE9/UA4WHX CE9/VE3LYC CE9/VE3LYC/P CE9/WW3TRG XR90IARU XR90RG XR96IARU XR9N",
    "114": (
        "2O0YLX 2Q0YLX 2R0IOM 2V0IOM 2V0YLX G6ICR GB0AOA GB0BEA GB0IOM GB0MST GB0WWA GB100TT GB19CIM GB1MSG GB1RT "
        "GB1SOI GB22GD GB2IOM GB2MAD GB2RT GB2WB GB3KCD GB4COM GB4IOM GB4JDF GB4MGR GB4MNH GB4MNX GB4SPT GB4WXM GB5LB "
        "GB5MOB GB5TD GB70D GO0OUD GQ0OUD GR0AMD GR0HWA GR0OUD GR6AFB GR6ICR GV0OUD GV3YEO GV6AFB GV7HTG MB100TT "
        "MO1CLV MQ0CCE MQ1CLV MR0CCE MR3LJB MR3MLD MV3YLX"
    ),
    "116": "5J0TT 5K0BG 5K0C 5K0LR 5K0T HJ0JAP",
    "117": "4U0ITU 4U150ITU 4U1ITU 4U1WRC 4U2WRC",
    "120": "HC8MA",
    "122": (
        "2Q0YAY 2R0ODX GB0JSA GB19CJ GB22GJ GB2BYL GB2JSA GB3KCJ GB50JSA GB5OJR GB70J GB8LMI GB9WWA GO8PVL GQ7LJJ "
        "GQ8PVL GR6TMM MO0ASP MQ0ASP MR0ASP MR0RZD MV0ASP"
    ),
    "123": "KJ6BZ",
    "124": "FR/F5NHJ/E FR5IZ/E TO4E TO4WW",
    "126": (
        "R01DTV/2 R10RLHA/2 R10RTRS/2 R1255F R1336FO R14CWC/2 R15CWC/2 R15CWC/2/QRP R18SRB R1NW/2 R1QAP/2 R2/DK2AI "
        "R2/DL1YMK R2/N6TCZ R2/R6AF R2/UA6LV R2/UR0MC R2024B R21GGGR R22GGGR R22GGR R25ARCK/2 R2MWO R310A/2 R325B "
        "R325BF R330BF R330RBF R3HW/2 R3OG/2 R3RRC/2 R3SRR/2 R3XA/2 R5K/2 R5QA/2 R60A R680FBO R6AF/2 R777AN R7LV/2 "
        "R900BL/2 RA/DL5WW RA/DL6KV RA/EU1FY RA/EU1FY/P RA/SP7VC RC18KA RD22FU RJ22DX RK30FO RK3QS/2 RK8A/2 RL8C/2 "
        "RM9I/2 RM9IX/2 RN1B/2 RN3GM/2 RP2F RP2K RP70KB RP70KG RP70MW RP70WB RP75GC RP75IGS RP75KB RP75MW RP75STP "
        "RP76GC RP76IGS RP76KB RP80BF RP80VPO RP81BF RT9T/2 RU5A/2 RU5D/2 RV1CC/2 RV1CC/M RV21NY RV30DX RV3MA/2 "
        "RV3UK/2 RV60YG RV9WZ/2 RW9QA/2 RX3AMI/2 RX9SR/2 RY1AAA/2 RZ6HB/2 UA6Q/M UE08F UE90WTA"
    ),
    "130": "R50KEDR R50SK R50YG R55SAT R80KEDR RG50SK U7GL",
    "142": "AU7RS VU3EBX",
    "146": "YL/LY1CM/LH",
    "147": (
        "VJ2L VK2/SP9FIH VK2/W7BRS VK2BYF/VK9 VK2GEL/9 VK2GPL/9 VK2GPL/VK9 VK2IAY/9 VK2LHW VK3AFW/9 VK3TKB/9 VK3YQS/9 "
        "VK3YQS/VK9 VK4YQS VK5CP/9 VK9/OG1M VK9/OH1VR VK9/OH3JR VK9/OH3X VK9ALH VK9APX VK9CLF VK9DJ VK9DLX VK9EHH "
        "VK9GLX VK9HR VK9IR VK9LA VK9LB VK9LF VK9LU VK9LW VK9OL VK9PN VK9YL VK9ZLH"
    ),
    "150": "VI90ANZAC VI90IARU VI9POL VK90ABC VK90AR VK9AR VK9MAV",
    "153": (
        "AX/VK0TH AX0LD AX0MQI AX0MT AX0TH VK0AVT VK0KEV VK0M/ZL4DB/P VK0MM VK0MQ VK0MQI VK0MT VK0TH ZL4DB/P/VK0M"
    ),
    "161": "HK0NA HK0TU HK3JJH/0M HK5MQZ/0M HK5QGX/0 HK5QGX/0M",
    "162": (
        "T8HRC TX1A TX1B TX1CW TX24HAID TX3SAM TX4A TX5CW TX5FS TX5L TX60CNES TX8A TX8B TX8C TX8CW TX8D TX8F TX8JOTA "
        "TX8NC TX90IARU"
    ),
    "166": (
        "AA1UQ AA2YL AB2HV AB2QH AB9HF AB9OQ AC8CP AD5KT AD6YP AE6DU AF4IN AF4KH AF6EO AG6BC AH2U AJ6K AK1JA K0FRI "
        "K3AVS K3WO K8RN KB5UAB KB9LQG KC2WIK KC7SDC KC9GQX KD7GJX KF7COQ KG2QH KG6GQ KG6SB KG7DCN KH2GV KH2O KH2VL "
        "KL7QOL KO6JPQ KQ1J KW2X KY6H N4VUC N6EAX N7NNG N8CS NA1M NB9G NH2B NH2FG NO3V NS0C W1FPU W2OTO W3FM W7KFS "
        "WE1J WO2G"
    ),
    "169": "TO0X TO2FH TO2TT TO3K TO4M TO4VV TO5LA TO6OK TO7BC TO7GJ TO7RJ TO8FH TO8MZ TX0P TX5M TX5NK TX7LX",
    "170": "ZL75 ZL75KO ZL75WARC ZL80FOC ZL90IARU ZM50GW ZM50LA ZM50MAUQ ZM80WB",
    "171": "VK9GMW",
    "175": (
        "TX0A TX0M TX0QRP TX0T TX14TOM TX2AH TX3T TX4FO TX4N TX4T TX4VK TX5EG TX5J TX5JF TX5NH TX5TES TX5U TX5X TX6A "
        "TX6D TX6T TX7EME TX7XG"
    ),
    "176": "3D5X",
    "177": (
        "7N3CNW/JD1 8J150CB/JD1 8J1ZIU/JD1 8N1AQ/JD1 JA6GXK/JD1 JD1/7N3CNW JD1/8J150CB JD1/8J1ZIU JD1/8N1AQ "
        "JD1/JA6GXK JD1/JD1BIC JD1/JD1BNA JD1/JD1YAB JD1/JE6XPF JD1/JE7IZM JD1/JF1ZIU JD1/JF3CTR JD1/JF7MTO "
        "JD1/JF8HIQ JD1/JG1RHN JD1/JG8NQJ JD1/JH1EFP JD1/JI2AMA JD1/JK1PCN JD1/JR8XXQ JD1BCK JD1BIC/JD1 JD1BME JD1BMM "
        "JD1BNA/JD1 JD1BND JD1M/JI2AMA JD1YAA JD1YAB/JD1 JD1YBJ JE7IZM/JD1 JF1ZIU/JD1 JF3CTR/JD1 JF7MTO/JD1 "
        "JF8HIQ/JD1 JG1RHN/JD1 JG8NQJ/JD1 JH1EFP/JD1 JI2AMA/JD1 JK1PCN/JD1 JR8XXQ/JD1"
    ),
    "180": "SV1GA/A SV2/SV1RP/T SV2ASP SV2RSG/A SY2A",
    "185": "H40/H44RK",
    "189": "AX9YL VJ9N VK2CA/9 VK2XSE/9 VK3CBV/9 VK3YB/9 VK9CNC VK9CNF VK9MTO VK9WI VK9XIC VK9YB",
    "191": (
        "E50W E51AMF E51D E51JAN E51LYC E51M E51MAN E51MBX E51MKW E51MQT E51MWA E51PDX E51PEN E51PT E51QMA E51QQQ "
        "E51TUG E51UFF E51WL E51WWB ZK1/AC4LN/N ZK1HCC ZK1KDN ZK1MA ZK1NCF ZK1NCI ZK1NCP ZK1NDK ZK1NJC ZK1QMA ZK1TTG "
        "ZK1TUG ZK1WL"
    ),
    "192": "8J130TAM/JD 8N1OGA JQ1CJK/P",
    "199": "3Y0X",
    "202": (
        "AA2ZN AB2DR AB3DP AC3HI AF4OU AF5IZ AG4CD AI4EZ AL7KI K1D K1K K1NDN K1PT K1QM K2IDA K4C/LH K4LCR K4PFH K4V "
        "K4VIC K5DTC K5YJR K6BOT K6VH K7D K8EME K9P KA2ABJ KA2GNG KA2MBR KA2UCX KA2YGB KA3PNP KA3ZFY KA3ZGQ KA4ROB "
        "KA7URH KA9UTY KB0AQB KB0JRR KB0TEP KB1CKX KB1GIW KB1IJU KB1JMX KB1KDP KB1RHJ KB1RUQ KB1TUA KB1UEK KB1UNX "
        "KB1UZV KB1ZKF KB2ALR KB2BVX KB2CIE KB2FJY KB2KWB KB2MMX KB2MRS KB2NMT KB2NYN KB2OIF KB2OMN KB2OPK KB2OPM "
        "KB2QQK KB2QXZ KB2RYP KB2TID KB2TSM KB2VHY KB2VIC KB2WKT KB2YKJ KB2YLE KB3BPK KB3BTN KB3LUV KB3SBO KB3TTV "
        "KB8ZVP KB9OWX KB9RZD KB9YVE KB9YVF KC1CRV KC1CUF KC1DRV KC1IHB KC1IHO KC1JLY KC1KZI KC1RDY KC1TBC KC2BZZ "
        "KC2CTM KC2DUO KC2EMM KC2ERS KC2ERU KC2EWB KC2GRZ KC2HAS KC2JNE KC2LET KC2MY KC2TE KC2UXP KC2VCR KC3EUQ "
        "KC3GEO KC3JYF KC4ADN KC5DKT KC5FWS KC8BFN KC8IRI KD2BK KD2GQL KD2KPC KD2RCT KD2VAF KD2VEC KD2VQ KD2YJI "
        "KD5DVV KD5PKH KD7LEI KD9GIZ KD9MRY KD9PLJ KD9TWW KE0AYJ KE0GFK KE0SH KE1MA KE3WW KE4GGD KE4GYA KE4SKH KE4THL "
        "KE4WBS KE4WUE KE5FUS KE5LNG KF3BJ KF4KPO KF4LHX KF4TZG KF4VYH KF4WTX KF5YGN KF5YGX KF6OGJ KF7FQ KG4DLA "
        "KG4EEG KG4EEL KG4IRC KG4IVO KG4VCC KG5AFY KG5FVY KG6WWV KG7BLF KG9KG KH2RU KH4AA KI4LRJ KI4RGF KI4TSW KI4WOA "
        "KI4WOB KI5JBR KI5JZC KI5KQH KJ4KZN KJ4LOZ KJ4PMZ KJ4TAT KJ4UPN KJ4UXJ KJ4VSD KJ6OV KK4AOZ KK4BXJ KK4DCX "
        "KK4EBE KK4FAM KK4FKY KK4GKZ KK4HLB KK4WDN KK6USA KM4DNE KM4GAU KM4VDZ KM4WGI KM4YBN KM4YSR KM4ZJW KM4ZWY "
        "KM6CTO KM6NFV KN4AWH KN4GNO KN4GYF KN4IBD KN4IDV KN4IGP KN4ILO KN4INP KN4JCC KN4KPX KN4KPY KN4MNT KN4NAR "
        "KN4NLZ KN4ODN KN4QBT KN4QZZ KN4SKZ KN4TNC KN4UAN KO4EKW KO4KSF KO4PCQ KP2H KP2Z KR4SQ KU4JI KX4GB N0JNA "
        "N0XAR N1CN N1HRV N1JDX N1JFL N1NHN N1QVU N1RWD N1SCD N1SZM N1VMY N1XZZ N1YAY N1ZJC N2DSS N2FVA N2IBR N2KKN "
        "N2KUE N2LTE N2OUS N2PGO N2VWV N2WCS N2ZXE N3UCQ N3VIJ N3VVW N3YUB N3ZII N4AKO N4ANI N4CIE N4JZD N4LER N4MMT "
        "N4NDL N4UXG N5YXK N6HWF N6NVD N6RHF N7BPT N8TJH NB0G NP2R/4 W1AW/PR W4ASC W4I W5KMP W9NKE WA2RVA WA4BCR "
        "WA6RIV WB2HMY WB5YOF WB7ADC WB7VVV WB9JS WD2EMS WH6GRD"
    ),
    "206": (
        "4U0IARU 4U0R 4U100QO 4U10NPT 4U18FIFA 4U1A 4U1VIC 4U1WED 4U1XMAS 4U2STAYHOME 4U2U 4U30VIC 4U500M 4U70VIC "
        "4U75A 4UNR 4Y1A C7A"
    ),
    "213": "TO0A TO1E TO1K TO1O TO2EME TO4X TO5D TO5M TO5SM TO5T TO8AN TO9PL TO9W",
    "216": "HK3JJH/0A HK3JJH/0B",
    "217": "XR0ZY",
    "223": "2MT 2O0YYY/P 2Q0XYL/P 2Q0YYY/P 2SZ",
    "225": (
        "I/DF9HC II0BV II0C II0CDS II0D II0EUDX II0FDR II0GD II0IADU II0IAML II0IARU II0ICH II0ICV II0IDP II0IGNL "
        "II0ITR II0M II0MQP II0OVF II0P II0PAX II0QSE II0R II0ROMA II0RSB II0SB II0SB/MM II0SRE II0SRT/P II3EUDX IO0C "
        "IO0MMI IO0WRTC IO0WWA IP0A IP0Y IQ0AAI IQ0AG IQ0AH IQ0AI IQ0AK IQ0AL IQ0AM IQ0EH IQ0HO IQ0ID IQ0JY IQ0NU "
        "IQ0NV IQ0OG IQ0OH IQ0PM IQ0QP IQ0SS IQ0US IQ0UT IQ0XP IR0A IR0APTT IR0AWW IR0EO IR0FOC IR0IABJ IR0IADU "
        "IR0IDP IR0IDP/1 IR0IDP/2 IR0IDP/3 IR0LVC IR0MDC IR0RCAG IR0RIVA IR0ROLB IR0SAR IR0WWA IW0HRI IY0GA IY0GM "
        "IY0NV"
    ),
    "227": "4U60UO",
    "233": "ZQ2HRH ZQ2YN",
    "234": (
        "ZK1/AC4LN ZK1AKF ZK1AKX ZK1APM ZK1ASQ ZK1AXU ZK1BS ZK1CG ZK1EAA ZK1ETW ZK1JD/J ZK1KH ZK1NDS ZK1NFK ZK1SCQ "
        "ZK1SDE ZK1SSB ZK1USA ZK1VVV ZK1XXC"
    ),
    "235": "VP0SG VP8CA VP8CKB VP8DIF VP8DKX VP8DOZ VP8GEO VP8GI VP8SGB VP8SGI VP8SGK",
    "236": "SV54FF SV94MIKIS SV94THEO SX50AHH SX52OA SX5FOC SX90IARU SX94MIKIS",
    "238": "AY1ZA LU1DMZ/Z LU1WGB/Z LU1ZA LU2ERA/Z LU3DO/Z LU4ZD LW1ZA VP8ORK VP8PIG VP8PJ VP8SIG",
    "240": "VP8STI VP8THU",
    "241": (
        "BY/R1ANF CA8WCI/9 CV0A D88S DP1ANF DT8A EA/FT5YK EA/FT5YK/P EA1CYK/P EA1CYK/VP8 EA4FZR ED3RKL HC/FT5YK "
        "HF0/R1ANF HF0ANT HF0APAS HF0ARC HF0PAS HF0POL/LH HF0QF HL0KSJ HL8KSJ I1SR KC4/HF0POL LU/R1ANF LU1ZC LU1ZI "
        "LU1ZI/HF0POL LU1ZS LU4AA/Z LU4CJM/Z LU8DIP/Z LW8DOH/Z LZ0A OA0/FT5YJ OA0MP OL0ANT R1/HF0POL R1ANF "
        "R1ANF/HF0POL R1ANF/MM R1ANF/VP8 R1ANY RI1ANB RI1ANF RI1ANF/FF RI1ANO RI20ANT RI44ANT RI50ANO RI59ANT "
        "VP8/EA1CYK VP8/EA1CYK/P VP8/LZ1UQ VP8/LZ2UU VP8DJK ZX0ECF ZX0GTI"
    ),
    "247": "9M2/PG5M 9M4SDX 9M4SLL 9M6/LA6VM 9M6/LA7XK 9M6/N1UR 9M6/OH2YY DX0JP DX0K DX0NE DX0P",
    "262": "U8JB",
    "265": (
        "2O0BAD 2O0HBO 2O0HRV 2O0MFB 2O0TWA 2O0VEP 2O0VGW 2O0VIM 2O0WAI 2O0ZXM 2Q0BSA 2Q0ETB 2Q0HEZ 2Q0HRV 2Q0MFB "
        "2Q0NIE 2Q0SXG 2Q0TWA 2Q0VEP 2Q0VIM 2Q0WMN 2Q0ZXM 2R0IRZ 2R0KPY 2R0KYE 2R0MFB 2R0PTX 2R0RMD 2R0RVH 2R0TCA "
        "2R0TMR 2R0VAX 2R0VEP 2R0VIM 2R0WAI 2R0WMN 2V0CSB GB0AAN GB0AEL GB0ARM GB0AS GB0AVB GB0BIG GB0BMS GB0BPM "
        "GB0BTC GB0BVC GB0C GB0CBS GB0COA GB0CSC GB0DDF GB0EBG GB0EG GB0FMF GB0FMH GB0GDI GB0GLS GB0GPF GB0KC GB0KKM "
        "GB0LNR GB0LSP GB0LVA GB0MAH GB0MFD GB0OGC GB0PAT GB0PDY GB0PSM GB0QE GB0REL GB0RSL GB0SPD GB0TCH GB0TGN "
        "GB0USR GB0VC GB0WOA GB100BOS GB100RNR GB106TBC GB150WCB GB16SW GB1918EKN GB19CGI GB19CNI GB1AFP GB1BPM "
        "GB1DDG GB1HSC GB1IMD GB1PAT GB1RM GB1ROC GB1RP GB1SPD GB1SRI GB1TMD GB1UAS GB1WWC GB22GI GB2AD GB2AS GB2BCM "
        "GB2BCW GB2BDS GB2BOA GB2CA GB2CRU GB2CSC GB2DCI GB2DMR GB2DPC GB2EL GB2IL GB2LL GB2LOL GB2MAC GB2MRI GB2OGI "
        "GB2PAT GB2PDY GB2PP GB2PSW GB2REL GB2SDD GB2SPR GB2STI GB2STP GB2SW GB2UAS GB2WL GB3KCI GB3NGI GB4AFD GB4CSC "
        "GB4CTL GB4NHS GB4ONI GB4PS GB4SPD GB4UAS GB50AAD GB50CSC GB5ALV GB5BIG GB5BL GB5BRC GB5DPR GB5EA GB5MEW "
        "GB5NCL GB5NHS GB5OMU GB5OTA GB5PAT GB5SPD GB6EPC GB6IMD GB6SJP GB6SPD GB6VCB GB70I GB75VEC GB8BKY GB8BRM "
        "GB8DDY GB8DS GB8EGT GB8ELF GB8ERN GB8GLM GB8HRH GB8HRM GB8JV GB8KC GB8KCC GB8LWF GB8NHS GB8NIC GB8PJE GB8SJA "
        "GB8SJC GB8SJP GB8SPD GB8STM GB8UKR GB8WWA GB90RSGB/82 GB90SOM GB9AFD GB9BOB GB9GDP GB9HRH GB9LQV GB9RAF "
        "GB9SPD GB9UGP GB9VED GO0AQD GO0BJH GO0DUP GO3KVD GO3MMF GO3SG GO4DOH GO4GID GO4GUH GO4LKG GO4NKB GO4ONL "
        "GO4OYM GO4SRQ GO4SZW GO6MTL GO7AXB GO7KMC GO8YYM GQ0AQD GQ0AZA GQ0BJG GQ0NCA GQ0PGC GQ0RQK GQ0TJV GQ0UVD "
        "GQ1CET GQ3KVD GQ3MMF GQ3SG GQ3UZJ GQ3XRQ GQ4DOH GQ4GID GQ4GUH GQ4JTF GQ4LKG GQ4LXL GQ4NKB GQ4ONL GQ4OYM "
        "GQ4SZW GQ4TAJ GQ6JPO GQ6MTL GQ7AXB GQ7JYK GQ7KMC GQ8RQI GQ8YYM GR0BJH GR0BRO GR0DVU GR0RQK GR0RWO GR0UVD "
        "GR1CET GR3GTR GR3KDR GR3SG GR3WEM GR4AAM GR4DHW GR4DOH GR4FUE GR4FUM GR4GID GR4GOS GR4GUH GR4KQU GR4LXL "
        "GR4NKB GR6JPO GR7AXB GR7KMC GR8RKC GR8RQI GR8YYM GV1BZT GV3KVD GV3SG GV4FUE GV4GUH GV4JTF GV4LXL GV4SRQ "
        "GV4WVN GV7AXB GV7THH M0KXR M8TSH M9SMC M9WGP MO0ALS MO0BDZ MO0CBH MO0IOU MO0IRZ MO0JFC MO0JML MO0JST MO0KYE "
        "MO0LPO MO0MOD MO0MSR MO0MVP MO0RRE MO0RUC MO0RYL MO0TGO MO0VAX MO0ZXZ MO3RLA MO6AOX MO6NIR MO6TUM MO6WAG "
        "MO6WDB MO6YDR MQ00QS MQ0AIH MQ0ALS MQ0BDZ MQ0BPB MQ0GGB MQ0ILE MQ0IRZ MQ0JFC MQ0JQS MQ0JST MQ0KAM MQ0KYE "
        "MQ0MOD MQ0MSR MQ0MVP MQ0RMD MQ0RRE MQ0RUC MQ0RYL MQ0RZA MQ0TGO MQ0VAX MQ0ZXZ MQ3CID MQ3GHW MQ3RLA MQ3STV "
        "MQ5AFK MQ6AOX MQ6BJG MQ6GDN MQ6WAG MQ6WDB MQ6WGM MQ7WJL/P MR0GDO MR0GGB MR0ILE MR0JFC MR0KQU MR0LPO MR0MOD "
        "MR0MSR MR0MVP MR0NOR MR0RUC MR0SAI MR0SMK MR0TFK MR0TLG MR0TMW MR0VAX MR0WWB MR1CCU MR3RLA MR3TFF MR3WHM "
        "MR5AMO MR6CCU MR6CWC MR6GDN MR6MME MR6MRJ MR6OKS MR6OLA MR6PUX MR6WAG MR6XGZ MR7DXL MV0ALS MV0GGB MV0IOU "
        "MV0JFC MV0JLC MV0MOD MV0MSR MV0MVP MV0TGO MV0VAX MV0WGM MV0ZAO MV1VOX MV6DTE MV6GTY MV6NIR MV6TLG"
    ),
    "276": "FR/F6KDF/T FR5ZU/T",
    "277": "TO200SPM TO2U TO5FP TO80SP TO8FP",
    "279": (
        "2O0BSE 2O0BZB 2O0HJS 2O0IMP 2O0IOB 2O0IVG 2O0LJM 2O0TOK 2O1MIC 2O1SJB 2Q0BSE 2Q0BZB 2Q0FYG 2Q0GUI 2Q0HJS "
        "2Q0IMP 2Q0IOB 2Q0JHY 2Q0JOK 2Q0JVR 2Q0KAU 2Q0LDO 2Q0SNT 2Q0TAX 2Q0TOK 2Q0YCG 2Q1MIC 2Q1SJB 2R0BOO 2R0BSE "
        "2R0BXN 2R0BZB 2R0DES 2R0DXR 2R0FYG 2R0GLI 2R0HJS 2R0IMP 2R0IOB 2R0ISM 2R0JVR 2R0KAU 2R0NCM 2R0OXX 2R0XZA "
        "2R0YCG 2R0ZPS 2R1MIC 2R1SJB 2V0GUL 2V0IVG 2V0JCH 2V0KAU 2V0TAX 2V1HFE 2V1MIC 2V1SJB G0FBJ G0HCQ G0JCE G1R "
        "G1T G4WZG G4X G5RDX G5RRR GA6NX/LH GB071RE GB0AFT GB0ALK GB0ATS GB0AYR GB0BAJ GB0BCG GB0BCK GB0BD GB0BDC "
        "GB0BNA GB0BNC GB0BOA GB0BOC GB0BOL GB0BSS GB0BWT GB0CCF GB0CHL GB0CLH GB0CML GB0CNL GB0CSG GB0CSL GB0CWF "
        "GB0CWS GB0DAM GB0DAW GB0DBS GB0DEB GB0DHL GB0DOD GB0DPC GB0DPK GB0DUN GB0DXQSL GB0EMT GB0EPC GB0FFD GB0FFS "
        "GB0FSG GB0FW GB0GDS GB0GGR GB0GRN GB0GTD GB0GTS GB0HHW GB0HLD GB0JOG GB0KEY GB0KGS GB0KKS GB0KLP GB0KLT "
        "GB0LCS GB0LCW GB0LTM GB0ME GB0MLM GB0MOD GB0MOG GB0MOL GB0MSL GB0MUL GB0NGG GB0NHL GB0NHS GB0NMB GB0NRL "
        "GB0OH GB0OYT GB0OZE GB0PLS GB0POS GB0PPE GB0PSW GB0QPC GB0RGC GB0RTB GB0SAA GB0SBC GB0SCD GB0SFM GB0SHP "
        "GB0SI GB0SIC GB0SIM GB0SJR GB0SK GB0SKG GB0SKY GB0SLB GB0SRC GB0SSB GB0TA GB0TH GB0THL GB0TNL GB0TT GB0TTC "
        "GB0TTS GB0WHR GB0WIM GB0WRH GB1002ZE GB100BCG GB100MAS GB100MUC GB100ZET GB10SP GB150NRL GB18FIFA GB198END "
        "GB198KHZ GB19CGM GB19CS GB1AJ GB1ASC GB1ASH GB1BD GB1BFL GB1BOL GB1CFL GB1COR GB1CWC GB1DAA GB1DHL GB1FB "
        "GB1FRS GB1FT GB1FVS GB1FVT GB1GEO GB1GND GB1HRS GB1KBR GB1KGG GB1KLD GB1LAY GB1LGG GB1LL GB1MAY GB1NHL GB1OL "
        "GB1PC GB1RB GB1RBL GB1RHU GB1RST GB1SLH GB1TAY GB1TMH GB1URC GB1WLG GB200LB GB20DXW GB20YOTA GB22GM GB250RB "
        "GB26KDR GB26RNLI GB2AES GB2AGG GB2AL GB2AMS GB2AST GB2AYR GB2BAJ GB2BD GB2BHM GB2BHS GB2BMJ GB2BOL GB2CAS "
        "GB2CCN GB2CCS GB2CG GB2CHC GB2CM GB2CMA GB2CR GB2CVL GB2CWR GB2DAS GB2DAW GB2DHS GB2DL GB2DRC GB2DT GB2DTM "
        "GB2ELH GB2EPC GB2FBM GB2FEA GB2FSM GB2FSW GB2GEO GB2GKR GB2GNL GB2GTM GB2GVC GB2HLB GB2HMC GB2IGB GB2IGS "
        "GB2IMG GB2IMM GB2INV GB2IOT GB2JCM GB2KDC GB2KDR GB2KGB GB2KLI GB2KW GB2LBN GB2LC GB2LCL GB2LCP GB2LCT "
        "GB2LDG GB2LEE GB2LG GB2LGB GB2LHI GB2LK GB2LMG GB2LO GB2LP GB2LS GB2LSS GB2LT GB2LXX GB2M GB2MAS GB2MBB "
        "GB2MDG GB2MN GB2MOF GB2MSL GB2MUC GB2MUL GB2NBC GB2NEF GB2NMM GB2OL GB2OWM GB2PBF GB2PG GB2QM GB2RB GB2RDR "
        "GB2RRL GB2RWW GB2SAA GB2SAM GB2SAS GB2SB GB2SBG GB2SBS GB2SHL/LH GB2SKG GB2SLH GB2SMM GB2SOH GB2SQN GB2SR "
        "GB2SSB GB2SUM GB2SWF GB2TAY GB2TDS GB2THL GB2TMH GB2TNL GB2TPL GB2TS GB2TSA GB2UFW GB2VCB GB2VEF GB2WAM "
        "GB2WBF GB2WG GB2WLS GB2WSS GB2YLS GB2ZE GB2ZL GB3ANG GB3GKR GB3KCM GB3LER GB3ORK GB3RMK/B GB3SWF GB3WOI "
        "GB40TCP GB4AAS GB4AST GB4BBR GB4BG GB4CDG GB4CGS GB4CMA GB4DAS GB4DHX GB4DTD GB4DUK GB4EPC GB4FFS GB4GD "
        "GB4GDS GB4GS GB4HRC GB4IE GB4IMF GB4JCM GB4JOA GB4JPJ GB4JYS GB4KAS GB4LER GB4MSE GB4NFE GB4PAS GB4SK GB4SKO "
        "GB4SLH GB4SMM GB4SRO GB4SWF GB4WWA GB50FVS GB50GDS GB50GT GB50JS GB5AAW GB5AG GB5AL GB5AST GB5BBC GB5BBS "
        "GB5BOH GB5C GB5CWL GB5DC GB5DHL GB5DX GB5EMF GB5FHC GB5FLM GB5JS GB5KCD GB5LSG GB5LTH GB5OL GB5RB GB5RO "
        "GB5RR GB5SI GB5TAM GB5TI GB5TP GB5VIZ GB5WAA GB60ANT GB60CRB GB6AAW GB6BEN GB6DD GB6TAA GB6WL GB6WLS GB6WW "
        "GB70M GB75CC GB75GD GB7SRW GB80GD GB8AYR GB8CSL GB8DX GB8FSG GB8FT GB8ONL GB8ROC GB8RU GB8RUM GB8URC GB8VED "
        "GB8VJ GB90RSGB/11 GB90RSGB/12 GB90RSGB/21 GB90RSGB/22 GB90RSGB/23 GB999SPC GB9AAW GB9AC GB9DAT GB9GEO GB9GVC "
        "GB9HRC GB9OO GB9ROC GB9UL GB9WAA GG100AGG GG100GA GG100GCC GG100GGP GG100GGR GG100GLD GG100SBG GO0AEG GO0AIR "
        "GO0BKC GO0DBW GO0DEQ GO0GMN GO0OGN GO0SYY GO0TUB GO0VRP GO0WEZ GO1BAN GO1BKF GO1MQE GO1TBW GO2MP GO3HVK "
        "GO3JIJ GO3NIG GO3VTB GO4BLO GO4CAU GO4CFS GO4CHX GO4CXM GO4DLG GO4EMX GO4FAM GO4FAU GO4JOJ GO4JPZ GO4JR "
        "GO4MOX GO4MSL GO4PRB GO4UBJ GO4VTB GO4WZG GO4XQJ GO6JEP GO6JRX GO6KON GO6LYJ GO6VCV GO7GAX GO7GDE GO7HUD "
        "GO7TUD GO7WEF GO8CBQ GO8MHU GO8SVB GO8TTD GQ0AEG GQ0AIR GQ0AZC GQ0BKC GQ0BWR GQ0DBW GQ0DEQ GQ0DUX GQ0FNE "
        "GQ0GMN GQ0HUO GQ0KWL GQ0MUN GQ0NTL GQ0OGN GQ0OPS GQ0RNR GQ0TKV/P GQ0VRP GQ0WEZ GQ0WNR GQ0WUR GQ1BAN GQ1BKF "
        "GQ1MQE GQ1TBW GQ3JIJ GQ3JQJ GQ3NIG GQ3NTL GQ3TKP GQ3TKV GQ3VTB GQ3WUX GQ3ZBE GQ3ZZA GQ4AGG GQ4ATA GQ4BAE "
        "GQ4BLO GQ4CAU GQ4CFS GQ4CHX GQ4CXM GQ4DLG GQ4ELV GQ4EMX GQ4ENF GQ4FAU GQ4FFF GQ4JOJ GQ4JPZ GQ4JR GQ4MSL "
        "GQ4OBG GQ4PRB GQ4UIB GQ4UPL GQ4VTB GQ4WZG GQ4XQJ GQ4YMM GQ5DX GQ6JEP GQ6JRX GQ6KON GQ6LYJ GQ7GAX GQ7GDE "
        "GQ7HUD GQ7TUD GQ7UED GQ7WEF GQ8CBQ GQ8IEM GQ8MHU GQ8PLR GQ8SVB GQ8TTD GR0AXY GR0AZC GR0CDV GR0DBW GR0EKM "
        "GR0GMN GR0GRD GR0HPK GR0HPL GR0HUO GR0OGN GR0OPS GR0PNS GR0SYV GR0TTV GR0TUB GR0UKZ GR0VRP GR0WED GR0WNR "
        "GR150NIB GR1BAN GR1MWK GR1TBW GR1ZIV GR3JFG GR3MZX GR3NIG GR3OFT GR3PPE GR3PYU GR3VAL GR3VTB GR3WFJ GR3WUX "
        "GR3YXJ GR3ZDH GR3ZZA GR4BDJ GR4BLO GR4CAU GR4CCN GR4CFS GR4CMI GR4CXM GR4DLG GR4EMX GR4EOU GR4FQE GR4GIF "
        "GR4JOJ GR4NSZ GR4PRB GR4SQM GR4VTB GR4XAW GR4XMD GR4XQJ GR4YMM GR5AUG GR5DX GR6JEP GR6JNJ GR6ZAK GR7AAJ "
        "GR7GAX GR7GDE GR7GMC GR7HHB GR7HUD GR7LNO GR7NZI GR7TUD GR7USC GR7VSB GR8CBQ GR8KJO GR8KPH GR8MHU GR8OFQ "
        "GR8SVB GR8VL GV0DBW GV0GMN GV0GRD GV0LZE GV0OBX GV0OGN GV0SYV GV0VRP GV1BAN GV3EEW GV3JIJ GV3NHQ GV3NIG "
        "GV3NKG GV3NNZ GV3PIP GV3ULP GV3VTB GV4BLO GV4EMX GV4HRJ GV4ILS GV4JOJ GV4KLN GV4LVW GV4PRB GV4VTB GV4XQJ "
        "GV6KON GV7DHA GV7GDE GV7GMC GV8AVM GV8DPV GV8LYS M0EDQ M0KTC M0TFU M3I M7HPC M7OWO M8DOI M8HZR M8IYV M8LAO "
        "M8NEG M8SNT M8UAT M8XZA M8YPH M9DEL M9SNW M9SRU M9STM M9YDD MB18FIFA MO0BFF MO0CWJ MO0CYR MO0DBC MO0DNX "
        "MO0FMF MO0GXQ MO0HZT MO0JST/P MO0KJG MO0KSS MO0NFC MO0SGQ MO0SJT MO0TGB MO0TSG MO0WKC MO0XXW MO0ZBH MO1AWV "
        "MO1HMV MO3BCA MO3BRR MO3GPL MO3OQR MO3TUP MO3UVL MO3YHA MO3YMU MO3ZCB/P MO3ZRF MO5PSL MO6BJJ MO6CCS MO6CHM "
        "MO6CRQ MO6DGZ MO6HUT MO6KAU MO6KSJ MO6MCV MO6SRL MO6TEW MQ0BNN/P MQ0BQM MQ0BRG MQ0CIN MQ0CXA MQ0CYR MQ0DFV "
        "MQ0DGR MQ0DHQ MQ0DNX MQ0DXD MQ0EPC MQ0EQE MQ0FMF MQ0FNR MQ0GGG MQ0GOR MQ0GXQ MQ0GYX MQ0HVU MQ0JNL MQ0KJG "
        "MQ0KSS MQ0LEN MQ0NFC MQ0NJC MQ0SCD MQ0SJT MQ0T MQ0TSG MQ0WKC MQ0XXW MQ0ZBH MQ1AWV MQ1HMV MQ1JWF MQ3BCA "
        "MQ3BRR MQ3ERZ MQ3FET MQ3OVK MQ3SVK MQ3UIX MQ3UVL MQ3YHA MQ3YMU MQ3ZRF MQ5PSL MQ6AQM MQ6BJJ MQ6CCS MQ6CHM "
        "MQ6CRQ MQ6DGZ MQ6HUT MQ6KAJ MQ6KAU MQ6KSJ MQ6KUA MQ6LMP MQ6MCV MQ7SHX MQ7WAB MR0BQN MR0CWB MR0CXA MR0DHQ "
        "MR0DWF MR0DXD MR0DXH MR0EPC MR0EQE MR0FME MR0FMF MR0GCF MR0GGG MR0GGI MR0GOR MR0HAI MR0HVU MR0JNL MR0KFR "
        "MR0OIL MR0POD MR0PSL MR0RDM MR0SGQ MR0SJT MR0T MR0TAI MR0TSG MR0TSS MR0VTV MR0WEI MR0XAF MR0XXP MR0XXW "
        "MR1AWV MR1HMV MR1JWF MR1VTB MR3AWA MR3AWD MR3BRR MR3DDQ MR3JFM MR3PTS MR3SVK MR3UIX MR3UVL MR3WJZ MR3XGP "
        "MR3YHA MR3YPH MR3ZCS MR5PSL MR6AHB MR6ARN MR6ATU MR6CHM MR6CTH MR6CTL MR6HFC MR6MCV MR6RLL MR6SSI MR6TMS "
        "MR7RVP MV0DXH MV0FME MV0FMF MV0GHM MV0HAR MV0LGS MV0NFC MV0NJS MV0SGQ MV0SJT MV0XXW MV1VTB MV3BRR MV3CVB "
        "MV3YHA MV3YMU MV5PSL MV6BJJ MV6KSJ MV6NRQ"
    ),
    "281": (
        "AM64KZ AM65KZ AM65OJE AM800CT AM800TUI AM95WARD AN92EXPO AO84CMC AO8M AO90A EA6SA/P EA8AAH EA8JR EA8RV/P "
        "EA9ADD EA9E/P EA9HU EA9LZ/P EF6 EG60BRILAT EG60GURU EG61GURU EG80NT EG90GL EG90IARU EG90IARU/1 EG90IARU/2 "
        "EG90IARU/3 EG90IARU/4 EG90IARU/5 EG90IARU/7 EG9FMS EH90ALL EH95E"
    ),
    "285": (
        "AJ2O K2AHU K2DER K3BMG K4JWO K5KFL K5KUB K5TP K8RF K9VV KA7KDU KB1MDZ KB1ZTY KB3ZUD KB9ALR KB9OFP KC2LMZ "
        "KC9MCN KD4CDL KD4SGB KD5QJN KD6SAE KD6SIY KD6VXI KE3QL KF2HC KF4CGR KF4MSI KF9EM KG4CZD KG4SZC KG5KHO KG5NSU "
        "KG6KVR KH2XQ KH2XR KI4FOE KI4FZD KI6BLD KJ6IR KL7NZ KO4ALI KR7O/R KV4/W2KW KV4AD KV4BA KV4BT KV4BW KV4CF "
        "KV4CQ/P KV4EY KV4FZ KV4HR KV4IH KV4JC KV4KW N1TKK N1VKI N2JVO N4QXL W0AIH/KV4 W0YNY W2AZK W2KW/KV4 "
        "W3K/KD2CLB W4LIS W7YDT WA4HLB WB2KQW WB4WFU WD8AHQ"
    ),
    "287": "4U0G 4U1AIDS 4U1G",
    "289": "4U1UN 4U50SPACE 4U60UN 4U64UN 4U70UN 4U75UN",
    "291": (
        "4U1WB AH0AB AH0AJ AH0AM AH0AX AH0BR AH0BV AH0BZ AH0C AH0CC AH0CH AH0CJ AH0CN AH0CS AH0CX AH0G AH0O AH0Q "
        "AH0RN AH0U AH0W AH2A AH2AH AH2AJ AH2AK AH2AL AH2AM AH2AP AH2AQ AH2AR AH2AV AH2AZ AH2BG AH2BW AH2BY AH2CF "
        "AH2CG AH2CZ AH2DB AH2DF AH2DG AH2DP AH2DR AH2DS AH2DY AH2EB AH2EH AH2EJ AH2EK AH2EM AH2H AH2JD AH2O AH2P "
        "AH2S AH2T AH2V AH2W AH2X AH2Z AH3B AH3D AH6A AH6AF AH6AL AH6AO AH6AR AH6AT AH6AU AH6AX AH6B/7 AH6BJ AH6BS "
        "AH6BV AH6C AH6CY AH6D AH6DA AH6DZ AH6EP AH6ES AH6ET AH6EZ AH6FC/7 AH6FF AH6FV AH6FX/4 AH6GA AH6HE AH6HK "
        "AH6HR AH6HS AH6HT AH6HX AH6I AH6IC AH6IJ AH6IP AH6IW AH6IX AH6JH AH6JN/4 AH6JN/M AH6JS AH6JZ AH6KB AH6KD "
        "AH6KG AH6KS AH6KT AH6LA AH6LE AH6LF AH6LQ AH6LS AH6MD AH6ME AH6MK AH6ML AH6MQ AH6MY AH6N AH6NE AH6NJ AH6NL "
        "AH6NP AH6NR AH6O AH6OB AH6OD AH6OM AH6OS AH6OT AH6OU AH6P AH6PA AH6PC AH6PD AH6PJ AH6PN AH6PW AH6QW AH6R "
        "AH6RA AH6RB AH6RE AH6RI AH6RS AH6S AH6SU AH6SV AH6TD AH6TI AH6TS AH6TX AH6UD AH6UK AH6UN AH6UU AH6UX AH6VM "
        "AH6VQ AH6VV AH6VW AH6W AH6WC AH6X AH6Y AH6YL AH6Z AH7A AH7D AH7DN AH7F AH7I AH7J AH7MI AH7MP AH7Q AH7U AH7Z "
        "AH8AC AH8AH AH8B AH8C AH8DX AH8K AH8M AH8O AH8P AH8R AH8S AH8T AH8Y AH9A AH9AC AH9B AH9C AL0A AL0AA AL0B "
        "AL0F AL0FT AL0G AL0H AL0I AL0K AL0N AL0P AL0Q AL0R AL0X AL0Y AL1A AL1AK AL1AS AL1B AL1CE AL1F AL1K AL1N AL1O "
        "AL1P AL1Q AL1S AL1VE AL2AK AL2B AL2C AL2E AL2F/4 AL2G AL2GR AL2I AL2J AL2N AL2O AL2S AL3A AL3C AL3E AL3G "
        "AL3L AL3M AL3Q AL3V AL3X AL4B AL4D AL4E AL4F AL4K AL4Q/7 AL4R AL4T AL4U AL4US AL4V AL4X AL5A AL5B AL5C AL5ET "
        "AL5IN AL5J AL5LV AL5M AL5O AL5P AL5W AL6A AL6B AL6M AL6U AL7AA AL7AB AL7AH AL7AK AL7AL AL7AM AL7AN AL7AU "
        "AL7AW AL7BA AL7BN AL7BQ AL7BR AL7BT AL7BX AL7C AL7CC AL7CG AL7CJ AL7CM AL7CQ AL7CR AL7CS AL7CV AL7CX AL7D "
        "AL7DD AL7DF AL7DQ AL7DR AL7DS AL7DU AL7EI AL7EJ AL7EK AL7EM AL7EP AL7EU AL7EW AL7F AL7FA AL7FB AL7FN AL7FO "
        "AL7FR AL7FU AL7FZ AL7G AL7GD AL7GF AL7GI AL7GK AL7GN AL7GQ AL7GS AL7GY AL7HB AL7HD AL7HG AL7HH AL7HI AL7HJ "
        "AL7HO/6 AL7HS AL7HU AL7HW AL7HY AL7IC AL7IH AL7II/5 AL7II/9 AL7IM AL7IS AL7IT AL7J AL7JB AL7JF AL7JJ AL7JN "
        "AL7JP AL7JR/7 AL7JS AL7JU AL7JV AL7JW AL7JY AL7KC/7 AL7KE AL7KF AL7KG AL7KK AL7KL AL7KN AL7KT AL7KV AL7L/5 "
        "AL7L/6 AL7L/7 AL7LB AL7LH AL7LI AL7LJ AL7LL AL7LP AL7LS AL7LU AL7LV AL7MH AL7MO AL7MQ AL7MR AL7ND AL7NI "
        "AL7NK AL7NL AL7NM AL7NN AL7NS AL7NY AL7NZ AL7O/0 AL7OA AL7OE AL7OG AL7OK AL7OL AL7OP AL7OW AL7OX AL7PB AL7PK "
        "AL7PL AL7PM AL7PR AL7PS AL7QG AL7QI AL7QL AL7QO AL7QQ AL7QR AL7QS AL7QZ AL7R AL7RB AL7RD AL7RE AL7RF AL7RG "
        "AL7RH AL7RI AL7RK AL7RL AL7RM AL7RN AL7RR AL7RS AL7RT AL7RU AL7RV AL7T AL7V AL7W AL7Z AL8A AL8E AL8F AL8L "
        "AL8Y AL9DB G4KHG/M G8ERJ GO4AZM GQ4AZM GR4AZM KH0AF KH0AS KH0BE KH0BF KH0BR KH0BU KH0BX KH0BZ KH0CA KH0CE "
        "KH0CG KH0CO KH0CU KH0CW KH0DH KH0DJ KH0DK KH0DW KH0EX KH0G KH0H KH0HQ KH0HR KH0JA KH0JJ KH0JO KH0K KH0LY "
        "KH0NI KH0QOL KH0SH KH0TL KH0UN KH0UV KH0V KH0X KH0XD KH0XO KH0Y KH0YT KH0ZZ KH2AB KH2AI KH2AK KH2AP KH2AR "
        "KH2AV KH2AY KH2BA KH2BD KH2BH KH2BI KH2BR KH2BX KH2C KH2CH KH2CW KH2CZ KH2D KH2DF KH2DN KH2DX KH2EA KH2EE "
        "KH2EH KH2EI KH2EP KH2EV KH2EW KH2FF KH2FI KH2FJ KH2GG KH2GM KH2GN KH2GUM/P KH2H KH2HB KH2IT KH2IW KH2JA "
        "KH2JB KH2JH KH2JK KH2JX KH2KD KH2KF KH2KH KH2KL KH2LB KH2LU KH2LW KH2LZ KH2MI KH2MV KH2NC KH2OJ KH2OP KH2P "
        "KH2PM KH2QE KH2QH KH2QJ KH2QL KH2QY KH2R KH2RK KH2RL KH2RP KH2SK KH2SL KH2SR KH2SX KH2TB KH2TG KH2TI KH2TJ "
        "KH2TQ KH2UG KH2UV KH2UY KH2UZ KH2VB KH2VM KH2XD KH2XN KH2XO KH2XP KH2XW KH2YG KH2YJ KH2YL KH2YO KH2Z KH2ZM "
        "KH3AC KH3AD KH3AG KH4AB KH4AF KH4AG KH6AB KH6ABA KH6AD KH6AE KH6AG KH6AHQ KH6ALN KH6AME KH6AS KH6BMD KH6BRY "
        "KH6BXZ KH6BZF/8 KH6CA KH6CG KH6CN KH6COL KH6COY KH6CQG KH6CQH KH6CS KH6CT KH6CTQ KH6CUJ KH6DAL KH6DAN KH6DB "
        "KH6DDW KH6DHF KH6DHK KH6DLK/0 KH6DM KH6DOT KH6DR KH6DUT KH6DX/M KH6DX/M6 KH6DZ KH6EAM KH6EB KH6ED KH6EE "
        "KH6EHF KH6EI KH6EO KH6ER KH6FE KH6FH KH6FHS KH6FKA/7 KH6FL KH6FOX KH6FQR KH6FQY KH6FU KH6GB KH6GBQ KH6GC "
        "KH6GDN KH6GEZ KH6GGC KH6GJV KH6GK KH6GKR KH6GN KH6GR KH6GRG KH6HDA KH6HFO KH6HHS KH6HJE KH6HNL KH6HO KH6HOU "
        "KH6HOW KH6HP KH6HPQ KH6HTV KH6HU KH6HWK KH6HZ KH6IA KH6ICQ KH6IDF KH6IHB KH6II KH6IK KH6IKC KH6IKH KH6IKI "
        "KH6IKL KH6ILR KH6ILT KH6IM KH6IMN KH6IMX KH6IO KH6IP KH6IPJ KH6IQD KH6IQX KH6ITI KH6ITY KH6JAU KH6JCC KH6JCT "
        "KH6JCV KH6JEM KH6JFH KH6JFL KH6JGA KH6JGD KH6JIM KH6JIQ KH6JJD KH6JJN KH6JJS KH6JKG KH6JKL KH6JKQ KH6JMK "
        "KH6JN KH6JNK KH6JNW KH6JNY KH6JPB KH6JPJ KH6JPO KH6JQW KH6JR KH6JRB KH6JRC KH6JRL KH6JRW KH6JS KH6JT KH6JTE "
        "KH6JTM KH6JUA KH6JUC KH6JUK KH6JUM KH6JUQ KH6JVF KH6JVL KH6JVS KH6JWG KH6JWJ KH6KG/5 KH6KI KH6KM KH6KN KH6KS "
        "KH6KT KH6KZ KH6LDO KH6LEM KH6LL KH6LO KH6LX KH6M KH6MB/5 KH6MF KH6MI KH6MJ KH6MT KH6MV KH6N KH6NA KH6NC "
        "KH6ND KH6NG KH6NI KH6NM KH6NN KH6NO KH6NR KH6NU KH6O KH6OE KH6OK KH6OM KH6OU KH6OV KH6OY KH6OZ KH6PG "
        "KH6PGA/6 KH6PM KH6PR KH6PRD KH6PU KH6PX KH6QAI KH6QAJ KH6RD KH6RE KH6RF/1 KH6RF/M KH6RG KH6RON KH6RP KH6RV "
        "KH6RW KH6RY KH6SAT KH6SB KH6SEV KH6SKY KH6SM KH6SP/5 KH6SS KH6SU KH6SX KH6SZ KH6TG KH6TL KH6TO KH6TX KH6TY "
        "KH6UC KH6UK KH6UN KH6UQ KH6USA KH6UV KH6UW KH6UX KH6VC KH6VHF KH6VI KH6VM KH6VO KH6VT KH6VZ KH6WE KH6WH "
        "KH6WL KH6WOW KH6WX KH6WY KH6WZ KH6XG KH6XH KH6XJ KH6XS KH6XX/0 KH6YL KH7AC KH7AL KH7AR KH7AX KH7BC KH7BU "
        "KH7CB KH7CD KH7CF KH7CM KH7CO KH7CS KH7CU KH7CZ KH7DA KH7DF KH7DK KH7DM KH7DR KH7DY KH7EI KH7EM KH7FB KH7FC "
        "KH7FJ KH7FR KH7FU KH7G KH7GA KH7GF KH7GM KH7GZ KH7HA KH7HH KH7HJ KH7HM KH7HWK KH7HY KH7I KH7IC KH7IP KH7IZ "
        "KH7JE KH7JI KH7JM KH7JO KH7JR KH7LE KH7ME KH7MR KH7MX KH7NE KH7NI KH7NP KH7NS KH7OC KH7OV KH7OX KH7PL KH7QI "
        "KH7QJ KH7QL KH7QO KH7QS KH7QT KH7QU KH7R KH7RB KH7RD KH7RQ KH7RT KH7SB KH7SE KH7SP KH7SQ KH7SR KH7T KH7TG "
        "KH7TJ KH7TR KH7TW KH7UB KH7VB KH7VC KH7VD KH7VE KH7WK KH7WN KH7WO KH7WP KH7WR KH7WS KH7WU KH7WW KH7WX KH7X "
        "KH7XS KH7XT KH7XX/6 KH7Y KH7YD KH7ZC KH7ZD KH7ZT KH8AB KH8AC KH8AF KH8AH KH8AZ KH8BA KH8BG KH8CG KH8CN KH8CW "
        "KH8D KH8DO KH8E KH8FL KH8U KH8ZK KH9AA KH9AE KL0AA KL0AF KL0AG KL0AH KL0AI KL0AL KL0AN KL0AP KL0BG KL0BX "
        "KL0CA KL0CK KL0CM KL0CP KL0CW KL0D KL0DF KL0DG KL0DN KL0DR KL0DT KL0DW KL0EQ KL0ER KL0ET KL0EU KL0EX KL0EY "
        "KL0FF KL0FOX KL0GI KL0GL KL0GP KL0GQ KL0HP KL0HU KL0HZ KL0I KL0IF KL0IP KL0IR KL0IS KL0IW KL0IX KL0KC "
        "KL0KE/4 KL0KT KL0L KL0LB KL0LF KL0LN KL0LP KL0MG KL0MO KL0MP KL0MT KL0MW KL0N KL0NF KL0NM KL0NP KL0NR KL0NT "
        "KL0NV KL0NY KL0PC KL0PD KL0PE KL0PG KL0PM KL0PP KL0QD KL0QQ KL0QS KL0RA KL0RN KL0S KL0SA KL0SS KL0ST KL0SV "
        "KL0SZ KL0T KL0TF KL0TN KL0TQ KL0TR KL0TU KL0TV KL0TY KL0UA KL0UD KL0UP KL0VB KL0VD KL0VE KL0VH KL0VM KL0VU "
        "KL0VZ KL0W KL0WF KL0WH KL0WIZ KL0WN KL0WV KL0XI KL0XJ KL0XM KL0XN KL0XT KL0YD KL0ZA KL0ZF KL0ZL KL0ZU KL0ZY "
        "KL1A/2 KL1AA KL1AC KL1AE KL1AH KL1AK KL1AN KL1AS KL1AV KL1BM KL1BQ KL1CNN KL1CQ KL1DA KL1DJ KL1DN KL1DO "
        "KL1DS KL1DW KL1DY KL1DZ KL1ED KL1FE KL1FI KL1HA KL1HC KL1HE KL1HF KL1HS KL1HT KL1HX KL1IF KL1IG KL1J KL1JF "
        "KL1JO KL1JS KL1K KL1KJ KL1KM KL1KP KL1KU KL1KW KL1LA KL1LD KL1LE KL1LF KL1LV KL1LZ KL1MF KL1MJ KL1MM KL1MW "
        "KL1NER KL1NK KL1NO KL1NR KL1NS KL1OC KL1OH KL1OK KL1PA KL1PK KL1PM KL1PU KL1PV KL1QE KL1QL KL1QN KL1QV KL1RH "
        "KL1RV KL1RX KL1SD KL1SE KL1SF KL1SO KL1SS KL1TP KL1TQ KL1TS KL1TU KL1TV KL1U KL1UA KL1UM KL1UR KL1US KL1UW "
        "KL1V/M KL1VN KL1WD KL1WE KL1WG KL1WO KL1XF KL1XI KL1XK KL1XQ KL1XR KL1Y KL1YO KL1YY/7 KL1ZA KL1ZN KL1ZP "
        "KL1ZR KL1ZW KL2A KL2AK KL2AP KL2AX KL2BG KL2BO KL2BP KL2BV KL2BW KL2BY KL2BZ KL2CD KL2CQ KL2CV KL2CX KL2D "
        "KL2DM KL2EY KL2FD KL2FL KL2FU KL2GA KL2GB KL2GG KL2GP KL2GR KL2HC KL2HK KL2HN KL2HV KL2HX KL2IC KL2IT KL2JY "
        "KL2K KL2KL KL2KP KL2KY KL2LA KL2LC KL2LK KL2LN KL2LT KL2LU KL2LZ KL2MA KL2MB KL2MI KL2MP KL2MQ KL2MU KL2NI "
        "KL2NJ KL2NN KL2NP KL2NQ KL2NS KL2NU KL2NW KL2NZ KL2OH KL2OJ KL2OY KL2P KL2PB KL2PS KL2QE KL2QO KL2RA KL2RB "
        "KL2SX KL2TD KL2TK KL2TP KL2TR KL2TV KL2TZ KL2UM KL2UO KL2UP KL2UQ KL2UR KL2UY KL2VA KL2VK KL2WE KL2WF KL2WL "
        "KL2XF KL2XI KL2YD KL2YH KL2YI KL2YO KL2YQ KL2YU KL2ZJ KL2ZK KL2ZL KL3B KL3BG KL3DA KL3DB KL3DL KL3DM KL3DP "
        "KL3DY KL3EM KL3ET KL3EV KL3EZ KL3FA KL3FE KL3FI KL3FY KL3GK KL3HG KL3HK KL3HL KL3HM KL3HN KL3HQ KL3HX KL3HZ "
        "KL3IA KL3IC KL3IG KL3II KL3IM KL3IO KL3IQ KL3IW KL3JB KL3JC KL3JL KL3JY/6 KL3KB KL3KF KL3KG KL3KH KL3KI "
        "KL3KM KL3KS KL3KZ KL3LC KL3LO KL3LP KL3LU KL3LY KL3LZ KL3MA KL3MB KL3MC KL3MK KL3ML KL3MM KL3MW KL3MZ KL3NE "
        "KL3NO KL3NR KL3OK KL3OQ KL3PD KL3PG KL3PL KL3PP KL3PV KL3QS KL3QZ KL3RA KL3RG KL3RH KL3SA KL3SH KL3SM KL3SP "
        "KL3ST KL3T KL3TB KL3TD KL3TI KL3TQ KL3TW KL3TX KL3TY KL3UF KL3UK KL3UX KL3UY KL3VA KL3VJ KL3VN KL3VO KL3VQ "
        "KL3VR KL3WH KL3WM KL3WZ KL3X KL3XB KL3XJ KL3XS KL3YH KL3YQ KL3ZC KL3ZE KL4AO KL4BG KL4BK KL4BQ KL4BX KL4C "
        "KL4CO KL4CR KL4CX KL4CZ KL4DD KL4DV KL4DX KL4E KL4EG KL4EJ KL4EQ KL4FX KL4FZ KL4GD KL4GK KL4GW KL4H KL4HA "
        "KL4HO KL4IP KL4IU KL4IY KL4J KL4JN KL4JQ KL4K KL4KA KL4KF KL4KW KL4LM KL4LQ KL4LS KL4LV KL4MD KL4MI KL4NE "
        "KL4NG KL4NQ KL4NX KL4NZ KL4OG KL4PB KL4PQ KL4QG KL4QJ KL4QN KL4QW KL4QZ KL4R KL4RA KL4RKH KL4RL KL4RY KL4SN "
        "KL4T KL4TC KL4TP KL4UN KL4UZ KL4WQ KL4WV KL4X KL4XK KL4XR KL4YFD KL4Z KL4ZJ KL5A KL5AY KL5BE KL5BF KL5CD "
        "KL5CS KL5CX KL5DC KL5DY/4 KL5FE KL5GK KL5GR KL5GZ KL5HZ KL5JG KL5L KL5LC KL5LJ KL5ML KL5MM KL5NL KL5PT KL5PU "
        "KL5QM KL5R KL5TY KL5VE KL5VU KL5WY KL5X KL5YJ KL5YO KL5Z KL6BG KL6RG KL7A KL7AB KL7AD KL7AE KL7AF KL7AH "
        "KL7AK KL7AL KL7AN KL7AR KL7AT KL7AU KL7AW KL7AX KL7AZ KL7BB KL7BCD KL7BD KL7BDC KL7BGR KL7BH KL7BJ KL7BL "
        "KL7BOB KL7BR KL7BS KL7BT KL7BUR KL7BX KL7BXP KL7BZ/5 KL7BZL KL7C KL7CD KL7CE KL7CLH KL7CM KL7CN KL7CPO KL7CR "
        "KL7CT KL7CVW KL7CW/6 KL7CX KL7CY KL7DA KL7DAN KL7DB KL7DC KL7DF KL7DI KL7DJ KL7DK KL7DL KL7DLG KL7DM KL7DP "
        "KL7DS KL7DSI KL7DT/4 KL7DTJ KL7DU KL7DYS KL7DZQ KL7EA KL7EAE KL7EAL KL7EBE KL7EBN KL7EF KL7EFL KL7EH KL7EIN "
        "KL7EJ KL7EL KL7ELD KL7EMH KL7EP KL7EQQ KL7ET KL7EU KL7EZ KL7F KL7FB KL7FD KL7FDQ KL7FHI KL7FHK KL7FHX KL7FIR "
        "KL7FKO KL7FLR KL7FLY KL7FO KL7FOZ KL7FQR KL7FRQ KL7FS KL7FW KL7GA KL7GB KL7GCS KL7GF KL7GIC KL7GKW KL7GKY "
        "KL7GLK KL7GLL KL7GMQ KL7GN/M KL7GNW KL7GRF KL7GT KL7GU KL7H KL7HB KL7HBV KL7HDS KL7HE KL7HF KL7HFI/7 KL7HFV "
        "KL7HH KL7HI KL7HIM KL7HJR KL7HJZ KL7HLF KL7HM KL7HMK KL7HNY KL7HOT KL7HQL KL7HQR KL7HQW KL7HR KL7HSG KL7HSR "
        "KL7HSY KL7HV KL7HX KL7I KL7IAL KL7IBT KL7IBV KL7ID KL7IDM KL7IDT KL7IDY KL7IEI KL7IEK KL7IFK KL7IG KL7IGB "
        "KL7IHK KL7IIK KL7IK KL7IKP KL7IKR KL7IKV KL7IKZ KL7IL KL7IM KL7IME KL7IOP KL7IOW KL7IPS KL7IPV KL7ISB KL7ISE "
        "KL7ISN KL7ITF KL7IUC KL7IUI KL7IUQ KL7IUX KL7IV KL7IVK KL7IVY KL7IWC/7 KL7IWF KL7IWT KL7IWU KL7IXI KL7IXO "
        "KL7IXX KL7IYK KL7IZC KL7IZD KL7IZW KL7JAB KL7JAR KL7JAU KL7JAV KL7JB KL7JBB KL7JBE KL7JCQ KL7JDQ KL7JDS "
        "KL7JDY KL7JEA KL7JEF KL7JES KL7JEX KL7JFR KL7JG KL7JGJ KL7JGS KL7JHM KL7JIE KL7JIJ KL7JIM KL7JIQ KL7JIU "
        "KL7JJE KL7JJN KL7JKC KL7JKR KL7JKS KL7JKV KL7JO KL7JQ KL7JR KL7JT KL7JUL KL7JW KL7KA KL7KBN KL7KF KL7KG/7 "
        "KL7KNP KL7KRT KL7KSP KL7KSW KL7KSX KL7KTC KL7KTD KL7KTE KL7KTF KL7KTG KL7KTH KL7KTI KL7KTJ KL7KTK KL7KTL "
        "KL7KTM KL7KTN KL7KTO KL7KTP KL7KTQ KL7KTR KL7KTS KL7KTT KL7KTU KL7KTV KL7KTW KL7KTX KL7KTY KL7KTZ KL7KUA "
        "KL7KUB KL7KUC KL7KUD KL7KUE KL7KUF KL7KUG KL7KUH KL7KUI KL7KUJ KL7KUK KL7KUL KL7KUM KL7KUN KL7KUO KL7KUP "
        "KL7KUQ KL7KUR KL7KUS KL7KUT KL7KUU KL7KUV KL7KUW KL7KUX KL7KUY KL7KUZ KL7KVA KL7KVB KL7KVC KL7KVD KL7KVE "
        "KL7KVF KL7KVG KL7KVH KL7KVI KL7KVJ KL7KVK KL7KVL KL7KVM KL7KVN KL7KVO KL7KVP KL7KVQ KL7KVR KL7KVS KL7KVT "
        "KL7KVU KL7KVV KL7KVW KL7KVY KL7KVZ KL7KWA KL7KX KL7LG KL7LH KL7LI KL7LJ KL7LK KL7LS KL7LT KL7LX KL7LY KL7LZ "
        "KL7MA KL7MC KL7ME KL7MF KL7MG KL7MH KL7MJ KL7ML KL7MP KL7MQ KL7MR KL7MU KL7MV KL7MVX KL7MW KL7MY KL7MZ KL7NA "
        "KL7NCO KL7NE KL7NI KL7NL KL7NP KL7NT KL7NW KL7OA KL7OF KL7OG KL7OI KL7OL KL7OO KL7OP KL7OQ KL7OR KL7OS KL7OY "
        "KL7P/4 KL7PC KL7PE/M KL7PK KL7PM KL7PO KL7PS KL7PZ KL7QA KL7QC KL7QH KL7QK KL7QR KL7QT/7 KL7QU KL7QW KL7QX "
        "KL7R KL7RC KL7RF KL7RH KL7RI KL7RK KL7RM KL7RN KL7RS KL7RT KL7RV KL7RWS KL7RZ KL7S KL7SB/0 KL7SE KL7SFD "
        "KL7SG KL7SH KL7SK KL7SL KL7SP KL7SR KL7SV KL7SW KL7SY KL7T KL7TD KL7TJZ KL7TM KL7TN/5 KL7TU KL7TZ KL7U "
        "KL7UHF KL7UL KL7UP KL7USI/1 KL7USI/2 KL7USI/5 KL7UT KL7UV KL7V KL7VG KL7VK KL7VL KL7VN KL7VO KL7VP KL7VQ "
        "KL7VU KL7WA KL7WC KL7WI KL7WM KL7WN KL7WP KL7WT KL7WW KL7WY KL7XA KL7XF KL7XH KL7XI KL7XL KL7XP KL7XS KL7Y "
        "KL7YJ KL7YK KL7YL KL7YN KL7YQ KL7YT KL7YX KL7YY KL7YZ KL7ZD KL7ZH KL7ZT KL7ZW KL8DX KL8K KL8R KL8RV KL8SU "
        "KL8X KL9A KL9MEK KL9PC KL9R KL9RK KP2AE KP2AF KP2AS KP2AV KP2AZ KP2BH KP2BK KP2BU KP2BX KP2CB KP2CG KP2CH "
        "KP2CO KP2CR KP2CT KP2HC KP2JR KP2L KP2NP KP2QL KP2R KP2RF KP2U KP2US KP2V KP2X KP2XX KP2Y KP3AK KP3AMG KP3BL "
        "KP3BN KP3BP KP3CL KP3DF KP3FT KP3GE KP3J KP3JL KP3JOS KP3LM KP3M KP3O KP3RC KP3RK KP3SK KP3SW KP3U KP3UFO "
        "KP3VA/M KP3YL KP4AD KP4AK KP4AKB KP4AMC KP4AMG KP4AMR KP4AMZ KP4AOD KP4AQI KP4ASG KP4ATV KP4AVU KP4AWS "
        "KP4AYI KP4BBN KP4BEC KP4BEP KP4BJ KP4BLS KP4BM KP4BPR KP4CAM KP4CBP KP4CEL KP4CFL KP4CH KP4CI KP4CJ KP4CML "
        "KP4CPP KP4CSJ KP4CSZ KP4CV KP4CW KP4CZ KP4DA KP4DAC KP4DDS KP4DGF KP4DJT KP4DPQ KP4DQS KP4DSO KP4DX/6 KP4E "
        "KP4EBA KP4EC/1 KP4EDL KP4EF KP4EFZ KP4EH KP4EIA KP4EMY KP4ENK KP4ENM KP4EOP KP4EOR KP4ERR KP4ERT KP4ESC "
        "KP4EWA KP4FBS KP4FBT KP4FC KP4FCF KP4FDE KP4FF KP4FFO KP4FFW KP4FGI KP4FHA KP4FJE KP4FLP KP4FMD KP4FOB "
        "KP4FOF KP4FRR KP4G KP4GB/3 KP4GE/9 KP4GMC KP4GS KP4GVT KP4GW KP4HE KP4HMR KP4HN KP4HR KP4I KP4II KP4IP "
        "KP4IRI KP4IT KP4JB KP4JC KP4JCC KP4JDR KP4JE KP4JEL KP4JEV KP4JG KP4JLD KP4JMP KP4JOS KP4JR KP4JRB KP4JV "
        "KP4JWR KP4JY KP4KA KP4KD KP4KE/4 KP4KF KP4KWB KP4LEU KP4LF KP4LLA KP4LMD KP4LQ KP4LRB KP4LUV KP4LX KP4MA "
        "KP4MAS KP4MD KP4MHG KP4MLF KP4MMG KP4MPR KP4MR KP4MSP KP4N KP4NBI KP4ND KP4NHN KP4NI KP4NKE KP4NPL KP4NW "
        "KP4OI KP4OO KP4PEC KP4PF KP4PM KP4PMD KP4PRI KP4PW KP4Q KP4QT KP4R KP4RCD KP4REY KP4RGD KP4RGT KP4RMM KP4ROP "
        "KP4RRC KP4RT KP4RX KP4RZ KP4SL KP4SU KP4SV KP4SWR KP4TD KP4TL KP4TOM KP4TR KP4TT KP4UB KP4UFO KP4UK KP4USA "
        "KP4UV KP4UZ KP4VI KP4VMR KP4VO KP4VQ KP4VS KP4VW KP4VX KP4VZ KP4WG KP4WK KP4WM KP4WPD KP4WR KP4WW KP4WY KP4X "
        "KP4XO KP4XP KP4XX KP4XZ KP4YH KP4YLV KP4YM KP4YP KP4YY KP4ZB KP4ZD KP4ZEM KP4ZF KP4ZG KP4ZV KP4ZW KP4ZX "
        "NH0AD NH0C NH0F NH0H NH0K NH0O NH0V/5 NH0X NH0XP NH2A NH2AR NH2BD NH2BQ NH2BV NH2CW NH2DB NH2DC NH2DM NH2E "
        "NH2F NH2FT NH2FX NH2GY NH2H NH2JE NH2KD NH2KM NH2KR NH2KW NH2LA NH2LF NH2LH NH2LP NH2MS NH2MW NH2NG NH2NK "
        "NH2NO NH2OE NH2R NH2S NH2U NH2W NH6AC NH6AD NH6AE NH6AF NH6AJ NH6AU NH6AX NH6AY NH6AZ NH6B NH6BC NH6BD NH6BF "
        "NH6BK NH6BS NH6CF NH6CI NH6CJ NH6CN NH6CO NH6CP NH6DG NH6DM NH6DQ NH6DX NH6E NH6EF NH6EI NH6EU NH6FA NH6FF "
        "NH6FU NH6FV NH6FX NH6G NH6GE NH6GR NH6GZ NH6HE NH6HW NH6HX NH6HZ NH6IH NH6IK NH6IU NH6IV NH6J NH6JX NH6KF "
        "NH6KI NH6KN NH6L NH6LF NH6LM NH6LR NH6LW NH6MG NH6NG NH6NS NH6ON NH6OU NH6PK NH6QR NH6QT NH6R NH6RG NH6SF "
        "NH6SM NH6SO NH6SR NH6ST NH6SX NH6SZ NH6T NH6TD NH6TL NH6TS NH6U NH6VB NH6VJ NH6VR NH6WE NH6WF NH6WL NH6WQ "
        "NH6WR NH6XN NH6XP NH6XW NH6YE NH6YR NH6Z NH6ZA NH6ZB NH6ZE NH6ZW NH7A NH7AA NH7AG NH7AQ NH7AR NH7B NH7C "
        "NH7CC NH7CU NH7CY NH7DA NH7DZ NH7EM NH7FG NH7FI NH7FK NH7FL NH7FO NH7FS NH7FU NH7FV NH7FW NH7FZ NH7G NH7H "
        "NH7IE NH7IG NH7IH NH7JL NH7L NH7LZ NH7M NH7MA NH7MV NH7MY NH7N NH7NA NH7ND NH7NJ/6 NH7NJ/7 NH7NW NH7OC NH7OI "
        "NH7OL NH7OS NH7P NH7PF NH7PL NH7PM NH7PN NH7PT NH7PZ NH7Q NH7QQ NH7QV NH7R NH7RE NH7RM NH7RO NH7RS NH7RT "
        "NH7S NH7SH NH7SR NH7ST NH7SU NH7T/4 NH7TG NH7TK NH7TN NH7TR NH7TU NH7TV NH7UN NH7VA NH7VG NH7VZ NH7W NH7WB "
        "NH7WC NH7WE NH7WG NH7WT NH7WU NH7XJ NH7XM NH7XN NH7YE NH7YI NH7YK NH7YL NH7ZE NH7ZH NH8A NH8S NL4T NL5J NL5L "
        "NL5Y/4 NL7AH NL7AJ NL7AK NL7AR NL7AS NL7AU/4 NL7AX NL7AZ NL7BI NL7BU NL7BV NL7C NL7CC NL7CF NL7CH NL7CK "
        "NL7CM NL7CO NL7CQ NL7CU NL7CW NL7D NL7DC NL7DH NL7DY NL7EL NL7EO NL7ES NL7FC NL7FF NL7FJ NL7FK NL7FQ NL7FU "
        "NL7FX NL7FY NL7GE NL7GM NL7GN NL7GO NL7GU NL7GW NL7GY NL7HB NL7HH NL7HI NL7HK NL7HQ NL7HU NL7IB NL7IE NL7IH "
        "NL7IN NL7IV NL7IY NL7JB NL7JE NL7JH NL7JI NL7JJ NL7JN NL7JV NL7JY NL7JZ NL7K/5 NL7KB NL7KD NL7KL NL7KX NL7KZ "
        "NL7LC NL7LD NL7LE NL7LI NL7LJ NL7LO NL7LR NL7LY NL7MD NL7MO NL7MR NL7MS NL7MT NL7MW NL7N NL7NJ NL7NK NL7NL "
        "NL7NP NL7NV NL7O NL7OB NL7OE NL7OF NL7OI NL7OM NL7OP NL7OS NL7OT NL7P NL7PD NL7PJ NL7PN NL7PV NL7QC NL7QF "
        "NL7QI NL7RC NL7RL NL7RN NL7RO NL7RQ NL7SB NL7SG NL7SH NL7SI NL7SR NL7SX NL7T NL7TD NL7TK NL7TO NL7TP NL7TT "
        "NL7U NL7UE NL7UH NL7UI NL7UJ NL7UP NL7US NL7V/3 NL7VL NL7VP NL7VR NL7VS NL7VV NL7VX NL7WA NL7WD NL7WJ NL7WM "
        "NL7WY NL7XK NL7XM NL7XO NL7XT NL7XU NL7XX NL7YB NL7YI NL7YU NL7YY NL7YZ NL7ZF NL7ZG NL7ZL NL7ZM NL7ZN NL7ZP "
        "NL7ZZ NL9H NP2AA NP2AK NP2AQ NP2AU NP2AV NP2B NP2BB NP2BW NP2C/4 NP2CB NP2CC NP2CT NP2D NP2DB NP2DJ NP2DK "
        "NP2DL NP2DW NP2E NP2EE NP2EI NP2EM NP2EP NP2ET NP2F NP2FJ NP2FT NP2FV NP2FZ NP2G NP2GA NP2GG NP2GI NP2GM "
        "NP2GN NP2GW NP2HI NP2HQ NP2HS NP2HW NP2I NP2IE NP2IF NP2IJ NP2IS NP2IW NP2IX NP2JA NP2JS NP2JV NP2KL NP2KM "
        "NP2KS NP2KY NP2L NP2LC NP2LK NP2LW NP2MM NP2MN NP2MP NP2MR NP2MU NP2MY NP2NC NP2ND NP2O NP2OL NP2OO NP2OR "
        "NP2PA NP2PC NP2PN NP2PR NP2QF NP2QG NP2QH NP2RA NP2T NP2V NP2W NP2WJ NP2X/7 NP2Y NP3AX NP3BA NP3BL NP3C "
        "NP3CI NP3CM NP3CT NP3CV NP3E NP3ES NP3EU NP3FB NP3FR NP3FS NP3G NP3HD NP3HG NP3HN NP3HP NP3HU NP3IL NP3IP "
        "NP3IU NP3IV NP3JC NP3JL NP3K NP3KH NP3KM NP3KP NP3LN NP3LY NP3MM NP3MX NP3NA NP3NC NP3NT NP3OW NP3PG NP3PH "
        "NP3Q NP3QC NP3QE NP3QT NP3R NP3RG NP3ST NP3SU NP3TM NP3TY NP3UM NP3VG NP3VJ NP3WX NP3XP NP3XW NP3YN NP4AB "
        "NP4AC NP4AI NP4AO NP4AS NP4AV NP4AX NP4AZ NP4C/8 NP4CC NP4CK NP4CV NP4DQ NP4EA NP4EM NP4ES NP4FP NP4FT NP4GH "
        "NP4H NP4HV NP4I NP4IR NP4IT NP4IW NP4J NP4JL NP4JQ NP4JU NP4JV/7 NP4KM NP4KP NP4M NP4MV NP4ND NP4NQ NP4PF "
        "NP4RH NP4RJ NP4RT NP4RW NP4RZ NP4SY NP4TR NP4WB NP4WT NP4XB NP4XE NP4YZ NP4Z/2 NP4ZC NP4ZI VA2GLB/P VE1BES/M "
        "VE3ACW/M VE3CMB/M VE4AGT/M VE4CCN/M VE4XC/M WH0AAM WH0AAR WH0AAZ WH0AI WH0EWX WH0JSN WH0M WH0VL WH0W WH2A "
        "WH2AAT WH2ABI WH2ABJ WH2ABM WH2ABS WH2ACT WH2ACV WH2AJD WH2AJF WH2ALN WH2AT WH2B WH2C WH2G WH2HAO WH2J WH2M "
        "WH2S WH2T WH2U WH2US WH2W WH2X WH2Z WH6A WH6AAJ WH6AAK WH6ACF WH6ACK WH6ADS WH6AFM WH6AFV WH6AIR WH6AJS "
        "WH6AKV WH6AKZ WH6AM WH6ANA WH6ANB WH6ANH WH6AQ WH6ARN WH6ARU WH6ASB WH6ASW/M WH6AUL WH6AVU WH6AWF WH6AWO "
        "WH6AX WH6AZN WH6B WH6BB WH6BCB WH6BDR WH6BLM WH6BLT WH6BPL WH6BPU WH6BRQ WH6BSZ WH6BUL WH6BVL WH6BXD WH6BYJ "
        "WH6BYP WH6BYT WH6C WH6CCA WH6CCC WH6CCQ WH6CDU WH6CE WH6CEF WH6CF WH6CFK WH6CIL WH6CK WH6CKR WH6CMI WH6CMS "
        "WH6CMT WH6CN WH6CNC WH6CNF WH6CO WH6COM WH6CPO WH6CPT WH6CRE WH6CSG WH6CT WH6CTC WH6CTO WH6CTU WH6CUE WH6CUF "
        "WH6CUL WH6CUS WH6CUU WH6CUX WH6CVJ WH6CWD WH6CWS WH6CXA WH6CXB WH6CXE WH6CXN WH6CXT WH6CY WH6CYB WH6CYM "
        "WH6CYR WH6CZ WH6CZF WH6CZH WH6CZI WH6CZU WH6DAD WH6DAP WH6DAY WH6DBX WH6DCJ WH6DD WH6DHN WH6DJO WH6DKC "
        "WH6DKG WH6DKO WH6DLD WH6DLQ WH6DLS WH6DM WH6DMJ WH6DMP WH6DMS WH6DNF WH6DNT WH6DOA WH6DOC WH6DOL WH6DPA "
        "WH6DQ WH6DR WH6DRP WH6DSK WH6DSN WH6DSR WH6DST WH6DTH WH6DUJ WH6DUV WH6DVM WH6DVN WH6DVO WH6DVX WH6DWI "
        "WH6DWQ WH6DWR WH6DXA WH6DXJ WH6DXK WH6DXT WH6DYA WH6DYV WH6DYX WH6DYY WH6DZ WH6DZU WH6DZV WH6DZY WH6E WH6EAA "
        "WH6EAE WH6EAI WH6EB WH6EBA WH6EBH WH6EBX WH6ECJ WH6ECO WH6ECQ WH6EDP WH6EEC WH6EEF WH6EEG WH6EEL WH6EEN "
        "WH6EEZ WH6EFI WH6EFX WH6EFY WH6EGM WH6EHE WH6EHT WH6EHW WH6EHY WH6EI WH6EID WH6EIJ WH6EIK WH6EIN WH6EIQ "
        "WH6EIR WH6EJD WH6EJK WH6EJV WH6EKB WH6EKG WH6EKI WH6EKV WH6EKW WH6ELE WH6ELG WH6ELM WH6EMF WH6EMW WH6END "
        "WH6ENG WH6ENX WH6EOF WH6EOG WH6EPI WH6EQB WH6EQE WH6EQH WH6EQW WH6ERD WH6ERG WH6ERQ WH6ERS WH6ERU WH6ESS "
        "WH6EST WH6ETF WH6ETL WH6ETO WH6ETR WH6ETU WH6EUA WH6EUH WH6EVP WH6EVX WH6EWB WH6EWC WH6EWE WH6EXJ WH6EXQ "
        "WH6EXZ WH6EYJ WH6EYL WH6EZW WH6FAD WH6FAH WH6FAM WH6FAN WH6FAT WH6FBA WH6FBH WH6FBM WH6FCD WH6FCG WH6FCM "
        "WH6FCP WH6FCT WH6FDU WH6FEJ WH6FEU WH6FFA WH6FFB WH6FGK WH6FGM WH6FHF WH6FIR WH6FJR WH6FJZ WH6FKL WH6FKQ "
        "WH6FKT WH6FL WH6FOJ WH6FPR WH6FPS WH6FPV WH6FQ WH6FQG WH6FQH WH6FQI WH6FQK WH6FR WH6FRH WH6FTF WH6FTO WH6FTZ "
        "WH6FV WH6FWD WH6FXA WH6FZ WH6FZL WH6FZN WH6FZY WH6GAL WH6GBC WH6GCV WH6GDA WH6GEA WH6GEU WH6GEV WH6GEZ "
        "WH6GFE WH6GG WH6GHE WH6GHG WH6GHN WH6GHO WH6GID WH6GIH WH6GJD WH6GJI WH6GKB WH6GKR WH6GL WH6GMZ WH6GNA "
        "WH6GNK/4 WH6GOZ WH6GQ WH6GRC WH6GRE WH6GSX WH6GSY WH6GTV WH6GTY WH6GUA WH6GUP WH6GUZ WH6GV WH6GVX WH6GWI "
        "WH6GZR WH6HA WH6HCA WH6HDF WH6HDU WH6HDX WH6HQ WH6IF WH6IL WH6IO WH6IW WH6IZ WH6J WH6JO WH6JQ WH6JV WH6JW "
        "WH6KA WH6KC WH6KK WH6KN WH6KO WH6KQ WH6KU WH6L WH6LAK WH6LCM WH6LE WH6LH WH6LJ WH6LR WH6LZ WH6MA WH6MC WH6MK "
        "WH6MM WH6MS WH6MW WH6MY WH6NA WH6NE WH6NU WH6NZ WH6O WH6OA WH6OB WH6OH WH6OI WH6OL WH6OQ WH6OR WH6OY WH6PX "
        "WH6PZC WH6Q WH6QA WH6QB WH6QS WH6QV WH6RF WH6RN WH6RU WH6SB WH6SD WH6SKY WH6SL WH6SR WH6SU WH6SV WH6SW WH6TB "
        "WH6TD WH6TI WH6TK WH6TN WH6TT WH6U WH6UC WH6UD WH6UO WH6UR WH6USA WH6UU WH6VC WH6VH WH6VL WH6VM WH6VN WH6VR "
        "WH6WB WH6WHO WH6WX WH6X WH6XF WH6XI WH6XV WH6XX WH6YH WH6YM WH6YT WH6YX WH6ZF WH6ZH WH6ZR WH6ZV WH6ZW WH7A "
        "WH7AG WH7CY WH7DA WH7DB WH7DC WH7DE WH7DG WH7DH WH7DW WH7EVR WH7F WH7G WH7GC WH7GD WH7GX WH7GY WH7HQ WH7HU "
        "WH7HX WH7IN WH7IR WH7IV WH7IZ WH7JJ WH7L WH7LB WH7LJ WH7LP WH7MZ WH7NI WH7NS WH7OK WH7OO WH7P WH7PM WH7PV "
        "WH7PY WH7QC WH7R WH7RG WH7RR WH7RU WH7TC WH7TJ WH7TK WH7TN WH7TP WH7TR WH7TT WH7TY WH7UP WH7UZ WH7VM WH7VU "
        "WH7WP WH7WT WH7XK WH7XO WH7XP WH7XR WH7XU WH7YL WH7YM WH7YN WH7YQ WH7YR WH7YV WH7ZM WH7ZP WH7ZS WH8AAG "
        "WH8AAH WH8ABA WH9AAF WH9AAH WL0JF WL1M WL1ON WL1R WL2NAS WL3AF WL3DZ WL3T WL4B WL4JC WL4JD WL4T WL4X WL5E "
        "WL5H WL7A WL7AAW WL7ACO WL7ACQ WL7AEC WL7AF WL7AG WL7AGO WL7AHP WL7AIG WL7AIT WL7AIU WL7AJA WL7AL WL7AM "
        "WL7ANY WL7AO WL7AQ WL7AS WL7AT WL7ATK WL7AUL WL7AUY WL7AWC WL7AWD WL7AX WL7AXI WL7AZG WL7AZL WL7B WL7BA "
        "WL7BBD WL7BBV WL7BCR WL7BDG WL7BDH WL7BEV WL7BFI WL7BGD WL7BGF WL7BHI WL7BHJ WL7BHR WL7BKF WL7BKR WL7BLM "
        "WL7BM WL7BNQ WL7BON WL7BOO WL7BPY WL7BRV WL7BSW WL7BSZ WL7BT WL7BUI WL7BVN WL7BVS WL7BYD WL7BYO WL7BYZ WL7BZ "
        "WL7C WL7CA WL7CAZ WL7CBF WL7CC WL7CD WL7CEG WL7CES WL7CFM WL7CFO WL7CGU WL7CHA WL7CIA WL7CIB WL7CJA WL7CJC "
        "WL7CJK WL7CJY WL7CKJ WL7CKM WL7CKT WL7CL WL7CLI WL7CMV WL7COF WL7COL WL7COQ WL7CPA WL7CPE WL7CPI WL7CPL "
        "WL7CQE WL7CQF WL7CQH WL7CQK WL7CQT WL7CQX WL7CRJ WL7CRT WL7CSD WL7CSL WL7CSX WL7CTA WL7CTB WL7CTC WL7CTE "
        "WL7CTP WL7CTQ WL7CUP WL7CUY WL7CVD WL7CY WL7D WL7DD WL7DE WL7DN/6 WL7DO WL7DP WL7DW WL7E WL7EA WL7EKK WL7FC "
        "WL7FE WL7FI WL7FJ WL7FR WL7FT WL7FU WL7GG WL7GH WL7GT WL7GV WL7GX WL7H WL7HB WL7HC WL7HE WL7HK WL7HL WL7HP/7 "
        "WL7I WL7IG WL7II WL7IM WL7IO WL7IP WL7IQ WL7IS WL7IV WL7J WL7JAN WL7JB WL7JE WL7JF WL7JG WL7JJ WL7JL WL7JM "
        "WL7K WL7KG WL7KM WL7KS WL7KV WL7L WL7LB WL7LH WL7LK WL7LN WL7LX WL7LZ WL7M WL7MA WL7ME WL7MN WL7MP WL7MQ/5 "
        "WL7NL WL7NP WL7NU WL7OA WL7OG WL7OP WL7OS WL7OT WL7OU WL7OX WL7P WL7PA WL7PC WL7PJ WL7PO WL7PT WL7QC WL7QF "
        "WL7QR WL7QX WL7RA WL7RS WL7RV WL7S WL7SA WL7SD WL7SE WL7SF WL7SG WL7SO WL7SR WL7SV WL7T/P WL7TD WL7TG WL7U "
        "WL7UM WL7UN WL7US WL7UU WL7VC WL7VG WL7VK WL7VU WL7VV WL7W WL7WB WL7WC WL7WD WL7WF WL7WG WL7WK WL7WL WL7WM "
        "WL7WN WL7WO WL7WS WL7WU WL7XC WL7XE WL7XI WL7XJ WL7XO WL7XR WL7XW WL7XZ WL7YM WL7YQ/6 WL7YX WL7Z WL7ZM WL9N "
        "WP2AAO WP2AAT WP2ACY WP2ADG WP2AFZ WP2AGD WP2AGO WP2AGY WP2AHC WP2AHG WP2AHH WP2AIG WP2AIL WP2B WP2BB WP2C "
        "WP2F WP2FLY WP2G WP2H WP2J WP2L WP2MA WP2MG WP2N WP2P WP2Q WP2R WP2U WP2WP WP2XX WP3AC WP3AL WP3AY WP3BC "
        "WP3BX WP3CC WP3D WP3DW WP3EC WP3FK WP3FU WP3GN WP3HG WP3HL WP3IK WP3IM WP3JE WP3JM WP3JN WP3JQ WP3JU WP3K "
        "WP3KE WP3KU WP3LE WP3MB WP3MD WP3ME WP3NIS WP3NN WP3O WP3OG WP3OV WP3PF WP3PM WP3PW WP3QE WP3QH WP3QV WP3RJ "
        "WP3ST WP3TQ WP3U WP3VU WP3WE WP3WV WP3WZ WP3ZA WP3ZF WP3ZI WP3ZK WP3ZL WP3ZO WP3ZV WP4A WP4ADA WP4ADN WP4AIE "
        "WP4AIL WP4AIZ WP4AKE WP4ALH WP4AMQ WP4APJ WP4AQK WP4AVW WP4AZJ WP4B WP4BAB WP4BAT WP4BC WP4BD WP4BF WP4BFP "
        "WP4BGM WP4BIN WP4BJS WP4BK WP4BMU WP4BNI WP4BOC WP4BQV WP4BTQ WP4BXS WP4BZ WP4BZG WP4CB WP4CG WP4CGI WP4CJH "
        "WP4CJY WP4CKD WP4CKW WP4CLS WP4CMH WP4CNA WP4CPR WP4CUJ WP4CW WP4CWE WP4DC WP4DCB WP4DCK WP4DFC WP4DFK "
        "WP4DME WP4DMV WP4DNE WP4DP WP4DPX WP4DQB WP4DWH WP4DYP WP4EDM WP4EHY WP4ENX WP4EVA WP4EVL WP4EXH WP4EYW "
        "WP4FE WP4FEI WP4FJ WP4FKH WP4FL WP4FRK WP4FS WP4GAK WP4GER WP4GFH WP4GJL WP4GQR WP4GX WP4GYA WP4HFZ WP4HJF "
        "WP4HLY WP4HNF WP4HNN WP4HOX WP4HRK WP4HSQ WP4HSZ WP4HXS WP4IER WP4IF WP4IJ WP4IJK WP4IK WP4ILP WP4INP WP4IRU "
        "WP4IVW WP4IXT WP4IXW WP4IYE WP4IYJ WP4JC WP4JF WP4JKO WP4JKT WP4JMM WP4JMV WP4JNB WP4JOH WP4JQJ WP4JSP "
        "WP4JSR WP4JSV WP4JT WP4JVV WP4KAY WP4KBX WP4KCJ WP4KDH WP4KDN WP4KEK WP4KFP WP4KGE WP4KGI WP4KHN WP4KI "
        "WP4KJR WP4KJV WP4KKX WP4KNC WP4KOH WP4KPK WP4KQ WP4KRZ WP4KSK WP4KSP WP4KSU WP4KTD WP4KTF WP4KTU WP4KXP "
        "WP4KXX WP4KYC WP4KZZ WP4LBK WP4LC WP4LDG WP4LDL WP4LDP WP4LE WP4LEM WP4LEO WP4LEY WP4LFO WP4LHA WP4LHF "
        "WP4LKA WP4LKY WP4LLA WP4LLB WP4LMC WP4LMU WP4LNP WP4LOD WP4LOG WP4LQR WP4LSQ WP4LTA WP4LTI WP4LYI WP4LYV "
        "WP4MAE WP4MD WP4MDT WP4MDY WP4MFM WP4MJP WP4MJX WP4MKJ WP4MMV WP4MNV WP4MOC WP4MQF WP4MQN WP4MQX WP4MRB "
        "WP4MRN WP4MRT WP4MSD WP4MSX WP4MTN WP4MUJ WP4MVE WP4MVQ WP4MVV WP4MWB WP4MWE WP4MWK WP4MWS WP4MXE WP4MXN "
        "WP4MXP WP4MYG WP4MYI WP4MYK WP4MYL WP4MYM WP4MYN WP4MZO WP4MZR WP4NAE WP4NAI WP4NAK WP4NAQ WP4NBF WP4NBG "
        "WP4NBP WP4NBS WP4NDI WP4NEG WP4NEP WP4NFU WP4NIB WP4NKU WP4NKW WP4NLQ WP4NQA WP4NQL WP4NUV WP4NVL WP4NWV "
        "WP4NWW WP4NXG WP4NYL WP4NYQ WP4NYS WP4NYT WP4NYU WP4NZF WP4O/4 WP4O/M WP4OAT WP4OBC WP4OBD WP4OBH WP4OCO "
        "WP4OCZ WP4ODR WP4ODT WP4OEB WP4OEO WP4OFA WP4OFH WP4OFL WP4OFO WP4OHJ WP4OIG WP4OJK WP4OKB WP4OKI WP4OKS "
        "WP4OLM WP4OLN WP4OMG WP4OMV WP4ONR WP4OOI WP4OPD WP4OPF WP4OPY WP4OQH WP4ORZ WP4OS WP4OSB WP4OSH WP4OSQ "
        "WP4OTP WP4OTQ WP4OUE WP4OUP WP4OWV WP4OXA WP4OZK WP4OZP WP4P WP4PEP WP4PGY WP4PHS WP4PID WP4PJE WP4PLR "
        "WP4PPF WP4PR WP4PRA WP4PRI WP4PRV WP4PRX WP4PSN WP4PTE WP4PUR WP4PUV WP4PWN WP4PWS WP4PWV WP4PXG WP4PYL "
        "WP4PYM WP4PYU WP4PYV WP4PYZ WP4PZA WP4PZB WP4PZD WP4QER WP4QGV WP4QHU WP4QLB WP4QQA WP4R WP4RNL WP4RON "
        "WP4ROR WP4RPD WP4RPX WP4RQ WP4RRR WP4SSZ WP4TCE WP4TD WP4TGK WP4TX WP4UC WP4UFO WP4UM WP4UO WP4VL WP4VM "
        "WP4VW WP4XF WP4YG WP4ZW XL3TUV/M XM3CMB/M YL3IZ/MM"
    ),
    "292": "U8AG U8AH U8AI",
    "294": (
        "2O0CDY 2O0CGM 2O0CJI 2O0CVE 2O0DAA 2O0DUL 2O0DVP 2O0IDT 2O0JBJ 2O0OJA 2O0RMR 2O0RWF 2O0TRR 2O0UAA 2O0WDS "
        "2O0ZJA 2O12W 2Q0CDY 2Q0CGM 2Q0CLJ 2Q0CVE 2Q0DAA 2Q0IDT 2Q0LRV 2Q0MKG 2Q0MRS 2Q0OJA 2Q0OTL 2Q0RMR 2Q0RWF "
        "2Q0SVW 2Q0TRR 2Q0UAA 2Q0VAY 2Q0WDS 2R0BRR 2R0CDY 2R0CDZ 2R0CSS 2R0CVE 2R0DRB 2R0FLW 2R0HQA 2R0IDT 2R0JYN "
        "2R0OJA 2R0PHP 2R0PJP 2R0REX 2R0RWF 2R0TRR 2R0TYG 2R0XTP 2R0YKK 2R0YLW 2R1BRY 2R3SFC 2V0CDY 2V0CGM 2V0CLJ "
        "2V0CVL 2V0DAA 2V0DUN 2V0GME 2V0GNG 2V0KED 2V0WDS 2V1EPO G0X G5DXR G5MUT GB0AAW GB0AC GB0AD GB0AFD GB0AMC "
        "GB0ATM GB0AWE GB0AWS GB0BGP GB0BIC GB0BP GB0BRE GB0BTB GB0BVL GB0BYL GB0CAC GB0CAS GB0CBC GB0CCE GB0CEW "
        "GB0CFD GB0CGG GB0CLC GB0CQD GB0CSA GB0CSR GB0CTK GB0CVA GB0DFD GB0DMC GB0DMT GB0DS GB0DVP GB0ESM GB0EUL "
        "GB0FHD GB0FHI GB0FL GB0GDD GB0GIG GB0GIW GB0GLV GB0GMD GB0GRM GB0HBR GB0HEL GB0HGC GB0HLT GB0HMM GB0HMT "
        "GB0ILB GB0KF GB0L GB0LBG GB0LM GB0LVF GB0LVP GB0MFB GB0MFH GB0MIW GB0ML GB0MPA GB0MSB GB0MUU GB0MWL GB0NAC "
        "GB0NAW GB0NEV GB0NEW GB0NG GB0NLC GB0NMP GB0NWR GB0PBR GB0PEM GB0PGG GB0PLB GB0PLL GB0PSG GB0RME GB0RPO "
        "GB0RRS GB0RS GB0RSB GB0RSC GB0RSF GB0RTF GB0RVW GB0RWM GB0SCB GB0SDD GB0SGC GB0SH GB0SNW GB0SOA GB0SPE "
        "GB0SPS GB0STJ GB0TBL GB0TD GB0TL GB0TPR GB0TS GB0VCA GB0VEE GB0VHF GB0VK GB0VLY GB0WHH GB0WIW GB0WLH GB0WMZ "
        "GB0WUL GB0YG GB1004FTS GB100AB GB100BP GB100CSW GB100FTS GB100GGC GB100GGM GB100HD GB100LB GB100LSG GB100MCV "
        "GB100TMD GB10SOTA GB19CGW GB19CW GB19SG GB1AD GB1BAF GB1BER GB1BGS GB1BPL GB1BW GB1CCC GB1CDS GB1CHM GB1CPG "
        "GB1CR GB1DS GB1FHS GB1GLC GB1GLJ GB1HAS GB1HBL GB1HMM GB1HNF GB1HTC GB1HTW GB1JC GB1KEY GB1LSG GB1LW GB1LWF "
        "GB1MIS GB1MRD GB1MUL GB1MUU GB1OOC GB1ORM GB1PCA GB1PCS GB1PD GB1PGW GB1PJ GB1PLL GB1QTM GB1RTF GB1RW GB1SDB "
        "GB1SDD GB1SEA GB1SIW GB1SL GB1SOM GB1SPN GB1SSB GB1SSL GB1STC GB1STM GB1TDS GB1TR GB1WHR GB1WIW GB1WRD "
        "GB1WSM GB2000SET GB2003SET GB200HNT GB200TT GB22GW GB250TMB GB250TT GB26HOG GB26WIW GB2ADU GB2BEF GB2BGG "
        "GB2BOM GB2BOW GB2BPM GB2BYF GB2CDC GB2CI GB2COB GB2CRS GB2DWR GB2EI GB2FC GB2FLB GB2GFS GB2GGM GB2GLS GB2GOL "
        "GB2GSG GB2GTS GB2GVA GB2HDG GB2HMM GB2IMD GB2LBR GB2LM GB2LNP GB2LSA GB2LSH GB2MD GB2MGY GB2MIL GB2MLM GB2MM "
        "GB2MMC GB2MOP GB2NF GB2NPH GB2NPL GB2OOA GB2ORM GB2OTA GB2PRC GB2RFS GB2RSG GB2RTB GB2SAC GB2SCC GB2SCD "
        "GB2SCP GB2SFM GB2SIP GB2SLA GB2SSL GB2TD GB2TTA GB2VK GB2WAA GB2WFC GB2WHO GB2WIW GB2WNA GB2WRD GB2WSF GB2WT "
        "GB3HLS GB3KCW GB3LMW GB4ADU GB4AFS GB4AOS GB4BB GB4BCP GB4BIT GB4BOJ GB4BPL GB4BPR GB4BRS/P GB4CI GB4CTC "
        "GB4EUL GB4FAA GB4FTS GB4GM GB4GSS GB4HFH GB4HI GB4HLB GB4HMD GB4HMM GB4KCC GB4LMA GB4LRG GB4MBC GB4MD GB4MDH "
        "GB4MDI GB4MJS GB4MPI GB4MUU GB4NDG GB4NPL GB4NPT GB4NTB GB4ON GB4OST GB4PAT GB4PCS GB4PD GB4POW GB4RC GB4RME "
        "GB4RRS GB4RSL GB4SDC GB4SDD GB4SLC GB4SPP GB4SSP GB4SUB GB4TMS GB4TRC GB4TRS GB4UKG GB4WT GB4WWI GB4XT "
        "GB50ABS GB50EVS GB50GSR GB50RSC GB50SGP GB5AC GB5ANT GB5BPL GB5CJ GB5CS GB5FI GB5GEO GB5LAF GB5MD GB5ONG "
        "GB5PCL GB5PLH GB5PSJ GB5SIP GB5SJ GB5VEP GB5WT GB60DITP GB60ER GB60PW GB60SPS GB60VLY GB64MOD GB65BTF GB6AC "
        "GB6BLB GB6CRI GB6GGM GB6OQA GB6ORA GB6PLB GB6RNLI GB6TS GB6TSG GB6WT GB6WWA GB6WWT GB70BTF GB70W GB750CC "
        "GB75ATC GB75BB GB8HI GB8MD GB8ND GB8OAE GB8OQE GB8RAF GB8SOS GB8WOW GB8WT GB90RSGB/62 GB90RSGB/72 GB9GGM "
        "GB9KW GB9SOS GB9TQJ GG100ACD GG100ANG GG100CPG GG100RGG GG100SG GO0DIV GO0EZQ GO0EZY GO0JEQ GO0MNP GO0NPL "
        "GO0PLB GO0PNI GO0PUP GO0VKW GO0VML GO0VSW GO1DPL GO1IOT GO1JFV GO1MVL GO1PKM GO3PLB GO3UOF GO3XJQ GO4BKG "
        "GO4BLE GO4CQZ GO4DTQ GO4GTI GO4JKR GO4JUN GO4JUW GO4MVA GO4NOO GO4OKT GO4SUE GO4TNZ GO4WXM GO6IMS GO6NKG "
        "GO6UKO GO7DWR GO7SBO GO7VJK GO7VQD GO8BQK GO8IQC GO8JOY GO8OKR GQ0ANA GQ0DIV GQ0JEQ GQ0JRF GQ0MNO GQ0MNP "
        "GQ0MQU GQ0NPL GQ0POA GQ0PUP GQ0RYT GQ0SLM GQ0TQM GQ0VKW GQ0VML GQ0VSW GQ0WEE GQ0WVL GQ1FKY GQ1FOA/P GQ1HNG "
        "GQ1IOT GQ1JFV GQ1MVL GQ1NRS GQ1WRV GQ1ZKN GQ3IRK GQ3KJW GQ3PLB GQ3SB GQ3UOF GQ3VEN GQ3VKL GQ3WSU GQ3XJA "
        "GQ3XJQ GQ4BKG GQ4BLE GQ4BML GQ4CQZ GQ4CVT GQ4EZW GQ4FOC GQ4GSH GQ4GTI GQ4IIL GQ4JKR GQ4JUN GQ4JUW GQ4LZP "
        "GQ4MVA GQ4NOO GQ4OKT GQ4SUE GQ4VNS GQ4VZJ GQ4WXM GQ4XMR GQ6CZE GQ6GXH GQ6IMS GQ6ITJ GQ6NKG GQ6UKO GQ7BQK "
        "GQ7DWR GQ7FBV GQ7SBO GQ7UNJ GQ7UNV GQ7VJK GQ7VQD GQ8BQK GQ8IQC GQ8JOY GQ8OKR GR0ANA GR0DIV GR0DSP GR0HUS "
        "GR0JEQ GR0MYY GR0NPL GR0PSV GR0RYT GR0SYN GR0TKX GR0VKW GR0WGK GR1FJI GR1HNG GR1LFX GR1LHV GR1MCD GR1SGG "
        "GR1WVY GR1YQM GR3SB GR3SFC GR3TKH GR3UOF GR3XJQ GR4BKG GR4BLE GR4BML GR4CQZ GR4CVT GR4GNY GR4GTI GR4HZA "
        "GR4JUN GR4JUW GR4NOO GR4OGO GR4SUE GR4VSS/P GR4XXJ GR4ZOM GR5PH GR6NKG GR6SIX GR6STK GR6UKO GR6YML GR6ZDH "
        "GR7AAV GR7HOC GR7NAU GR7TKZ GR7UNV GR7VQD GR8BQK GR8IQC GR8OGI GR8TRO GV0ANA GV0DCK GV0DIV GV0EME GV0FRE "
        "GV0MNP GV0NPL GV1FKY GV1IOT GV1JFV GV1NBW GV1YQM GV3ATZ GV3TJE/P GV3UOF GV3WEZ GV3XJQ GV4BKG GV4BRS GV4CQZ "
        "GV4JKR GV4JQP GV4NQJ GV4PUC GV6BRC GV6JPC GV6NKG GV7UNV GV7VJK GV8IQC M0KWG M0TDZ M2000Y/97A M7KOD M8CYE "
        "M8ENA M8FBB M8PVZ M8RBW M9LPZ M9MMB M9MWZ M9SAE M9SAW M9TGX M9YCX MO0AQZ MO0ATI MO0COE MO0CVT MO0EQL MO0EZQ "
        "MO0GXE MO0HCX MO0IBZ MO0IML MO0KLW MO0LDJ MO0LLK MO0LUK MO0LZZ MO0MAU MO0MUM MO0MWZ MO0OWW MO0SGD MO0SGR "
        "MO0TBB MO0TMI MO0TTU MO0UPH MO0VVO MO1CFA MO1CFN MO3DAO MO3DQB MO3GKI MO3OJA MO3PUU MO3RNI MO3UEZ MO3WPH "
        "MO3YVO MO3ZCO MO6DVP MO6GWK MO6GWR MO6MAU MO6PAM MO6PLC MO6PUT MO6SEF MO6TBD MO6TBP MO6WLB MQ0AQZ MQ0ATI "
        "MQ0AWW MQ0CDO MQ0CNA MQ0CVT MQ0DHF MQ0EQL MQ0GWG/P MQ0GXE MQ0GYV MQ0HCX MQ0HMV MQ0IBZ MQ0IML MQ0LDJ MQ0LKX "
        "MQ0LLK MQ0LUK MQ0LZZ MQ0MAU MQ0MUM MQ0MWA MQ0MWZ MQ0OWW MQ0PAD MQ0RHD MQ0RUH MQ0SGD MQ0SGR MQ0TBB MQ0TMI "
        "MQ0TTU MQ0UPH MQ0USK MQ0VVO MQ0XMC/P MQ1CFA MQ1CFN MQ1EYO/P MQ1LCR MQ3DAO MQ3EPA MQ3GKI MQ3JAT MQ3NDB MQ3OJA "
        "MQ3USK MQ3WPH MQ3ZCB/P MQ5AND MQ5EPA MQ5VZW MQ6DVP MQ6IUT MQ6KLL MQ6MAU MQ6PAM MQ6PLC MQ6RHD MQ6SEF MQ6TBD "
        "MQ6TBP MQ7BUF MQ7DX MQ7KJC MR0AQZ MR0BXJ MR0CVT MR0DX MR0GUK MR0GXE MR0IDX MR0ION MR0JGE MR0LAO MR0LDJ "
        "MR0MAU MR0PJE MR0RLD MR0TTR MR0TTU MR0YAD MR0ZAP MR1CFN MR1EAA MR1LCR MR1MAJ/P MR1MDH MR3AVB MR3AVC MR3CBF "
        "MR3NYR MR3OBL MR3SET/P MR3UFN MR3XZP MR3YKL MR3YLO MR3YVO MR3ZCB/P MR5HOC MR6ADZ MR6IUT MR6JUY MR6KDA MR6VHF "
        "MR6YDP MR7KJC MR7OFS MV0AEL MV0BLM MV0EDX MV0GWT MV0GXE MV0HGY/P MV0IML MV0LLK MV0PJJ MV0RRD MV0SGD MV0SGR "
        "MV0TBB MV0TDQ MV0UAA MV0USK MV0VRQ MV0WYN MV1CFN MV1EYP/P MV3RNI MV6CQN MV6GWR MV6URC MV6ZOL"
    ),
    "296": "4O0A 4O5W 4O5Z 4U/DA1KY",
    "298": "TX8GC",
    "299": "9M0SEA 9M6/PA0RRS/2 9M6/ZS6EZ/2",
    "303": "VK9DWX",
    "308": "TI90IARU",
    "318": (
        "AJ3M/BY1RX DF4ZK/BY4BZB DJ7BU/BY4BZB F6AJA/BY4RJZ HZ1MD/BY4AOH JA0AZ/BY4AEE K0MD/BY1TX K5SF/BY1RX "
        "KD3TB/BY4BZB KT8X/BY4BNS N4OE/BY1TTY N4WV/BY1PK OD5LN/BY1TTY OM3UU/BY1CJL PG5M/BA4RF UA9OW/BY2HIT "
        "VE3FU/BY1TTY VE7AF/BY4AOH VO1AU/BY1TTY VR2SS/BY4AOH W0NB/BY1PK W0NB/BY4AA W1DF/BA7MY W1DF/BA7NO W4IM/BY1PK "
        "W6BBA/BD7PUZ W6BBA/BY7KTO W8NF/BY4AOH W8NF/BY4CYL WX8C/BY4AA"
    ),
    "324": "VU4SEA",
    "333": "K4CY/M K4CY/P",
    "339": "JD1BHH/6 JD1BPS/1",
    "442": "VERSION",
    "453": (
        "TO019IEEE TO0FAR TO0GL TO0MPB TO0R TO0WWA TO19A TO1PF TO1TAAF TO2DX TO2R TO2Z TO3R TO5R TO7CC TO7DL TO7K "
        "TO7PX TO90R TO974QO TO974REF"
    ),
    "460": (
        "3D22 3D2AG/P 3D2EU 3D2GC/P 3D2HY/R 3D2NV/P 3D2NV/R 3D2R 3D2RA 3D2RAT 3D2RI 3D2RO 3D2RR 3D2RRR 3D2RX 3D2V "
        "3D2VB/R 3D2Y"
    ),
    "462": "ZS70BAK ZS71SIG ZS75PTA ZS80VT ZS85SARL ZS85VDAM",
    "482": "4U/ON6TT/M",
    "489": "3D20CR 3D2C 3D2CCC 3D2CI 3D2CR 3D2CY",
    "501": "YU4WU",
    "506": "BS7H",
    "508": (
        "FO/AC4LN/A FO/DF6IC FO/DJ4OI FO/DL1AWI FO/DL1IAN FO/DL3APO FO/DL3GA FO/DL7FT FO/DL9AWI FO/F6CTL FO/F8CFU "
        "FO/G3BJ FO/HG9B FO/HG9B/P FO/IK2GNW FO/JA8BMK FO/K7AR FO/OH6KN FO/ON4AXU/A FO/SP5EAQ FO/UT6UD FO/W7GJ "
        "FO0CLA/A FO0ERI FO0FLA FO0FRY FO0HWU FO0MOT/P FO0SEV FO0WEG FO0WII FO5FD TX0HF TX2A TX3D TX5AQ TX5BTY TX5D "
        "TX5EU TX5N TX5RV TX5SPA TX5T TX5W TX5XG TX5Z TX6G TX7W TX9A"
    ),
    "509": (
        "FO/AC4LN/M FO/DJ7RJ FO/DL5XU FO/F5JRX FO/F6BFH/P FO/F6COW FO/F6EPY FO/F6GNZ FO/HA9G FO/IZ2ZTQ FO/JA0SC "
        "FO/JI1WTF FO/KA7OQQ FO/N7WLR FO/NX1P FO/OH1RX FO/ON4AXU FO/ON4AXU/M FO/SP9FIH FO/W6TLD FO0ELY FO0POM FO0TOH "
        "FO5QS FO8RZ/P K7ST/FO TX0SIX TX100REF TX4PG TX5A TX5SPM TX5VT TX7EU TX7G TX7L TX7M TX7MAS TX7MB TX7N TX7T "
        "TX7WW TX9W"
    ),
    "511": "4U1ET",
    "512": "FK8IK/C TX0AT TX0C TX0DX TX3A TX3X TX9",
    "513": "VP6A VP6D VP6DI VP6DIA VP6DX VP6UU VP6UU/VP6D",
    "515": "K9CS/KH8S KH6BK/KH8 KH8/WH7S KH8S/K3UY KH8S/NA6M KH8S/W8TN KH8SI",
    "516": "TO0T TO0Z TO1P TO2D TO2EE TO2SP TO3A TO3J TO3X TO4K TO5DX TO5E TO5FJ TO5RZ TO7ZG TO8YY",
    "521": "ST0R",
}
