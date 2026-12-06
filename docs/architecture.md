# 아키텍처 설계

## 네트워크 분리

- 은행 VPC 내부를 앱, 관리, LB, DB 용도로 분리했습니다.
- 신규 앱 서버는 Private Subnet에 위치하며 공인 IP를 할당하지 않았습니다.
- Public Subnet의 Bastion과 Secure Gateway는 관리자 접근을 위한 별도 경로입니다.
- DB용 Subnet은 Public 유형이었지만 Cloud DB의 Public 도메인은 미할당 상태였습니다. DB가 Private Subnet에 배치되었다고 주장하지 않습니다.

## 금융 API 경로

1. 핀테크 서버가 은행 도메인을 조회합니다.
2. DNS A 레코드는 내부 LB의 사설 IP를 반환합니다.
3. VPC Peering 및 Route Table을 통해 Private ALB에 접근합니다.
4. ALB가 HTTP 8000번 포트로 정상 Target에 요청을 전달합니다.
5. 은행 앱이 신용평가사 내부 LB에 신용점수를 요청하고 판정 결과를 DB에 저장합니다.
6. 은행 앱의 심사 결과가 핀테크로 반환됩니다.

Global DNS는 이름 해석을 제공할 뿐 사설 IP를 공인 인터넷에서 접근 가능하게 만들지 않습니다.

## 관리 접근

| 구분 | 연결 경로 | 용도 |
|---|---|---|
| Bastion | 관리자 → Bastion → 신규 앱 | SSH 관리 및 로컬 포트 포워딩 |
| Secure Access | 인증 사용자 → Secure Gateway → 허용된 리소스 | 신규 앱 운영 화면 TCP 8080 |
| 서비스 API | 핀테크 사설망 → Private ALB → 앱 | TCP 8000 |
| DB | 은행 앱 → Cloud DB | TCP 3306 |

운영 화면 8080은 공개 LB에 등록하지 않았습니다. 사용자별 접근 정책 및 ACG로 접근을 구분합니다. 실습 중 기존 서버의 SSH 접근 정책도 확인되었으므로 운영 화면만을 허용하는 단일 정책으로 전체 구성이 완전히 통일되었다고 주장하지 않습니다.

## 배포 전환

초기 공인 IP 기반 통신을 사설망으로 전환하고 신규 Private 서버를 Target Group에 추가했습니다. 검증 시점에 신규 서버와 기존 서버가 모두 UP이었습니다. 신규 서버가 A1/A2/A3의 실제 요청을 처리한 로그를 확인했지만 기존 Target의 완전한 제거는 확인되지 않았습니다.
