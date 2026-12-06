# 문제 해결 기록

실제 실습 중 확인된 현상과 해결·검증 내용을 요약합니다. 확인하지 못한 원인은 별도로 표시했습니다.

| 현상 | 점검 및 조치 | 검증 결과 |
|---|---|---|
| DB 조회에서 데이터베이스 선택 오류 | 앱 설정의 데이터베이스 이름 확인 및 지정 | 계좌·심사 기준·제휴사 테이블 조회 성공 |
| 신용평가사 호출에서 HTTP 503 | 로그에서 잘못 구성된 URL 문자열 확인, 설정값 재확인 및 앱 서비스 재시작 | 실제 대출 심사 HTTP 200 및 승인 응답 확인 |
| 신용평가사 사설 LB 연결 타임아웃 | VPC Peering, Route Table 및 상대 서비스 접근 경로 점검 | 이후 내부 LB Health Check 및 인증 정상 확인. 상대 측의 정확한 수정 사항은 확인되지 않음 |
| 외부 브라우저에서 은행 도메인 연결 실패 | DNS 조회 결과와 사설 LB 여부 구분 | 은행 서버에서 동일 도메인 Health Check HTTP 200. 외부 인터넷에서 직접 접근되지 않는 구조 확인 |
| 신규 Private 서버 직접 SSH 접속 실패 | Bastion을 통한 관리 경로 사용 | 신규 서버 접속, 앱 서비스 상태 및 DB 연결 확인 |
| Secure Access 허용 정책 목적지 등록 오류 | 기존 서버와 신규 서버 주소 구분, Secure Access Routes에 신규 서버 대역 등록 후 접근 정책 설정 | VPN 연결과 운영 화면 접근 확인 |

## 점검 순서

1. DNS 이름이 의도한 주소로 해석되는지 확인합니다.
2. VPC Peering과 양방향 경로 설정을 점검합니다.
3. ACG 및 대상 포트의 허용 여부를 확인합니다.
4. 대상 서비스가 실행 중이고 해당 포트를 수신하는지 확인합니다.
5. Health Check뿐 아니라 실제 API 요청과 서비스 로그를 확인합니다.

예시 명령 (실제 주소와 인증정보는 제외):

```bash
nslookup <bank-domain>
curl -i --connect-timeout 5 http://<internal-bank-endpoint>:8000/health
sudo systemctl status loanapp-api.service
sudo journalctl -u loanapp-api.service --no-pager | grep 'INFO assess' | tail -15
```

위 명령은 실습 환경의 접근 권한이 있는 운영자가 사용하는 점검 예시입니다.
