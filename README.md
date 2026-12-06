# NCP Private Banking Infrastructure

네이버 클라우드 플랫폼(NCP)에서 핀테크, 은행, 신용평가사 간 소액 대출 서비스가 사설망을 통해 연동되도록 구성한 교육용 팀 프로젝트입니다. 애플리케이션 개발 자체보다 네트워크 설계, 서비스 배치, 접근 제어와 통합 검증에 중점을 두었습니다.

## 프로젝트 개요

초기에는 공인 IP를 이용하여 API 연동을 검증했습니다. 이후 VPC Peering과 Private Application Load Balancer를 적용하고 은행 앱을 Private Subnet에 추가 배치했습니다. 운영자 접근 경로는 Bastion 및 Secure Access로 분리했습니다.

```mermaid
flowchart LR
    A["핀테크 A1 · A2 · A3"] -->|"VPC Peering / HTTP 8000"| LB
    subgraph B["B2 은행 VPC"]
        LB["Private ALB"] --> APP["신규 Private 은행 앱"]
        LB --> OLD["기존 은행 앱"]
        APP --> DB["Cloud DB for MySQL"]
        OLD --> DB
        J["Bastion"] -->|"SSH"| APP
        G["Secure Gateway"] -->|"허용된 운영 화면 8080"| APP
    end
    APP -->|"VPC Peering / 신용점수 조회"| C["신용평가사 내부 LB"]
    OLD --> C
    OP["운영자"] --> J
    OP -->|"VPN 인증"| G
    DNS["Global DNS"] -. "사설 LB 주소 해석" .-> LB
```

> 그림은 실습 검증 시점의 논리 구성입니다. 주소, 도메인, 계정 및 리소스 식별자를 공개하지 않습니다.

## 기술 및 구현

| 영역 | 구성 |
|---|---|
| Cloud | Naver Cloud Platform |
| Network | VPC, Public/Private Subnet, VPC Peering, Route Table |
| Traffic | Private Application Load Balancer, HTTP Health Check |
| Security | ACG, Bastion, Secure Access |
| Database | Cloud DB for MySQL |
| DNS | Global DNS A 레코드 |
| Operations | Linux, systemd, Gunicorn, curl, journalctl |

## 검증 결과

| 확인 항목 | 실습 결과 |
|---|---|
| 팀 간 VPC Peering | 8개 리소스 운영 상태 확인 |
| LB Target | 신규 Private 서버 및 기존 서버 모두 UP / HTTP 200 |
| 신용평가사 | 내부 LB 연결 및 인증키 검증 정상 |
| 핀테크 연동 | A1·A2·A3 모두 신규 서버에서 심사 요청 처리 확인 |
| 도메인 연결 | 사설 LB를 가리키는 도메인으로 Health Check HTTP 200 |
| 심사 데이터 | 누적 129건 |
| 대출 실행 데이터 | 누적 21건 |
| 계좌 데이터 | 57건 |
| Secure Access | 개인 사용자 VPN 연결 및 운영 화면 접근 확인 |

위 수치는 교육용 데이터베이스의 특정 검증 시점 누적값이며, 실제 금융 거래 실적이나 처리량 벤치마크가 아닙니다.

## 문서

- [인프라 구성 및 접근 흐름](docs/architecture.md)
- [문제 해결 기록](docs/troubleshooting.md)
- [검증 결과 및 한계](docs/validation.md)

## 프로젝트 범위와 보안

- 교육 과정에서 제공받은 애플리케이션을 사용한 팀 단위 인프라 실습입니다. 제공된 앱의 개발을 본 저장소의 자체 개발 성과로 주장하지 않습니다.
- 강사 제공 소스코드, 원본 CSV, 원본 발표자료와 콘솔 캡처는 배포 권한 및 민감정보 문제로 포함하지 않습니다.
- 실제 IP, 도메인, 계정, 접속키, 인증정보, 리소스 ID, 개인별 고객 기록은 공개하지 않습니다.
- 실제 금융 운영 환경에 필요한 고가용성, 스토리지 암호화, TLS 등은 이 실습에서 적용되지 않았습니다. 기존 서버를 Target에서 완전히 제외한 상태 및 5명 동시 VPN 접속은 확인되지 않았습니다.

본 저장소는 실행 가능한 은행 서비스가 아닌 인프라 구축 및 검증 과정에 대한 문서형 포트폴리오입니다.
