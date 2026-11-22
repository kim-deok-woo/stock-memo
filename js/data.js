window.STOCKS = [
  { name: "알파벳 C", ticker: "GOOG", type: "보유", kind: "주식", market: "미국", theme: "빅테크", note: "클라우드·TPU와 검색 AI가 장기 성장 논리. 대규모 투자가 실적으로 이어지는지 확인 필요." },
  { name: "테슬라", ticker: "TSLA", type: "보유", kind: "주식", market: "미국", theme: "테슬라·로보틱스", note: "단기 실적은 정체지만 로보택시·FSD 확대와 옵티머스 생산 시작으로 자율주행·로보틱스 논리가 실행 단계." },
  { name: "스페이스X", ticker: "SPCX", type: "보유", kind: "주식", market: "미국", theme: "우주", note: "스타링크의 높은 이익률과 AI 부문 성장이 성장 축. 설비투자가 매우 커서 현금창출력도 함께 봐야 함." },
  { name: "코카콜라", ticker: "KO", type: "보유", kind: "주식", market: "미국", theme: "소비", note: "글로벌 음료 브랜드." },
  { name: "SK하이닉스", ticker: "000660", type: "보유", kind: "주식", market: "국내", theme: "반도체", note: "메모리 반도체." },
  { name: "FOCUS 스페이스X밸류체인", ticker: "0255D0", type: "보유", kind: "ETF", market: "국내", theme: "우주", note: "스페이스X 밸류체인 관련 ETF." },
  { name: "RISE 테슬라고정테크100", ticker: "0047P0", type: "보유", kind: "ETF", market: "국내", theme: "테슬라·로보틱스", note: "테슬라 비중이 고정된 테크 ETF." },
  { name: "ACE 구글밸류체인액티브", ticker: "483340", type: "보유", kind: "ETF", market: "국내", theme: "빅테크", note: "구글 밸류체인 관련 액티브 ETF." },
  { name: "KODEX 미국S&P500", ticker: "379800", type: "보유", kind: "ETF", market: "국내", theme: "지수·배당", note: "미국 S&P500을 추종하는 ETF." },
  { name: "TIGER 테슬라채권혼합Fn", ticker: "447770", type: "보유", kind: "ETF", market: "국내", theme: "테슬라·로보틱스", note: "테슬라와 채권을 섞은 ETF." },
  { name: "ACE 엔비디아채권혼합", ticker: "448540", type: "보유", kind: "ETF", market: "국내", theme: "반도체", note: "엔비디아와 채권을 섞은 ETF." },
  { name: "ACE 미국배당퀄리티채권혼합", ticker: "0049K0", type: "보유", kind: "ETF", market: "국내", theme: "지수·배당", note: "미국 배당 품질 주식과 채권을 섞은 ETF." },
  { name: "ACE 테슬라밸류체인액티브", ticker: "457480", type: "보유", kind: "ETF", market: "국내", theme: "테슬라·로보틱스", note: "테슬라 밸류체인 관련 액티브 ETF." },
  { name: "RISE 엔비디아고정테크100", ticker: "0093B0", type: "보유", kind: "ETF", market: "국내", theme: "반도체", note: "엔비디아 비중이 고정된 테크 ETF." },
  { name: "1Q 미국배당TOP30", ticker: "0004G0", type: "보유", kind: "ETF", market: "국내", theme: "지수·배당", note: "미국 배당 상위 종목을 담는 ETF." },
  { name: "ACE 마이크로소프트밸류체인액티브", ticker: "483330", type: "보유", kind: "ETF", market: "국내", theme: "빅테크", note: "마이크로소프트 밸류체인 관련 액티브 ETF." },
  { name: "KODEX 테슬라밸류체인FactSet", ticker: "459560", type: "보유", kind: "ETF", market: "국내", theme: "테슬라·로보틱스", note: "테슬라 밸류체인 관련 ETF." },
  { name: "TSMC", ticker: "TSM", type: "후보", kind: "주식", market: "대만", theme: "반도체", note: "첨단 공정 수요가 강하고 2나노 확대 중. AI·고성능 연산 파운드리 논리. 2나노 초기 이익률 희석은 체크." },
  { name: "LVMH", ticker: "MC.PA", type: "관심", kind: "주식", market: "프랑스", theme: "소비", note: "여러 메종을 둔 럭셔리 그룹." },
  { name: "비자", ticker: "V", type: "관심", kind: "주식", market: "미국", theme: "결제", note: "디지털 결제 네트워크." },
  { name: "일라이 릴리", ticker: "LLY", type: "관심", kind: "주식", market: "미국", theme: "헬스케어", note: "헬스케어 제약 기업." },
  { name: "코스트코", ticker: "COST", type: "관심", kind: "주식", market: "미국", theme: "소비", note: "회원제 창고형 유통." }
];

window.THEMES = [
  { name: "반도체", blurb: "메모리·파운드리와 관련 ETF." },
  { name: "우주", blurb: "스페이스X와 그 밸류체인." },
  { name: "테슬라·로보틱스", blurb: "자율주행·로봇과 관련 ETF." },
  { name: "빅테크", blurb: "검색·클라우드·소프트웨어 주변." },
  { name: "소비", blurb: "음료, 럭셔리, 회원제 유통." },
  { name: "헬스케어", blurb: "제약." },
  { name: "결제", blurb: "디지털 결제 네트워크." },
  { name: "지수·배당", blurb: "시장 지수와 배당 관련 ETF." }
];

window.GLOSSARY = [
  { term: "파운드리", def: "다른 회사가 설계한 반도체를 위탁 생산하는 방식입니다." },
  { term: "2나노", def: "반도체 회로를 매우 미세하게 만드는 첨단 공정 세대를 이릅니다." },
  { term: "밸류체인", def: "한 기업의 제품이나 서비스를 만들고 이어 주는 관련 기업들의 흐름입니다." },
  { term: "액티브 ETF", def: "지수를 그대로 따라가지 않고, 운용하는 쪽에서 종목을 골라 담는 ETF입니다." },
  { term: "TPU", def: "구글이 만든 AI 연산용 반도체입니다." },
  { term: "FSD", def: "테슬라의 고도 운전자 보조·자율주행 소프트웨어(Full Self-Driving)입니다." },
  { term: "로보택시", def: "사람이 운전하지 않고 승객을 태워 이동하는 자율주행 택시를 이릅니다." },
  { term: "옵티머스", def: "테슬라가 개발 중인 사람 형태의 로봇입니다." },
  { term: "스타링크", def: "스페이스X의 위성 인터넷 서비스입니다." },
  { term: "메종", def: "럭셔리 그룹 안의 개별 브랜드 하우스를 이릅니다." },
  { term: "회원제 창고형 매장", def: "연회비를 내고, 창고처럼 꾸민 매장에서 물건을 사는 유통 방식입니다." },
  { term: "유기 성장", def: "환율이나 기업 인수 효과를 빼고, 본업이 얼마나 늘었는지를 본 성장입니다." }
];
