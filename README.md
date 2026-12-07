# NCP Private Banking Infrastructure

네이버 클라우드 플랫폼(NCP)에서 핀테크, 은행, 신용평가사 간 소액 대출 서비스가 사설망을 통해 연동되도록 구성한 교육용 팀 프로젝트입니다. 애플리케이션 개발 자체보다 네트워크 설계, 서비스 배치, 접근 제어와 통합 검증에 중점을 두었습니다.

6조의 B2 은행 환경을 다룹니다. 강사 제공 앱을 활용한 **팀 인프라 실습**이며, 확인된 개인 수행 범위는 아래에 별도로 표시했습니다.

## 공개용 자료

- [검증 시점과 목표 구조를 구분한 아키텍처 그림](docs/public/architecture.png)
- [공개용으로 새로 작성한 발표자료 PDF](docs/public/presentation.pdf)
- [민감정보를 제거한 실습 캡처 목록](screenshots/README.md)
- [자료별 출처와 확인 범위](docs/evidence.md)
- [공개 전 민감정보·파일 검사 결과](docs/publication-check.md)
- [직접 실행하는 로컬 검증 예제](examples/validation/README.md)

아키텍처는 실제 캡처가 아닌 논리 구성의 재구성입니다. PDF는 원본 PPT의 직접 변환본이 아니며, 확인된 사실과 공개 가능한 집계값으로 새로 작성했습니다.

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

![검증 시점과 목표 구조를 구분한 공개용 아키텍처](docs/public/architecture.png)

검증 시점에는 **기존·신규 Target이 모두 UP**이었습니다. 목표는 기존 Target 제외를 검증한 뒤 신규 Private 앱 중심으로 운영하는 것이며, 목표 구조의 완성 여부는 확인되지 않았습니다. DB Subnet은 Public 유형이고 DB Public 도메인은 미할당 상태였습니다.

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
| 팀 간 VPC Peering | 8개 리소스 운영 상태 확인 (상대 팀 8곳을 의미하지 않음) |
| LB Target | 신규 Private 서버 및 기존 서버 모두 UP / HTTP 200 |
| 신용평가사 | 내부 LB 연결 및 인증키 검증 정상 |
| 핀테크 연동 | A1·A2·A3 모두 신규 서버에서 심사 요청 처리 확인 |
| 도메인 연결 | 사설 LB를 가리키는 도메인으로 Health Check HTTP 200 |
| 심사 데이터 | 누적 129건 |
| 대출 실행 데이터 | 누적 21건 |
| 계좌 데이터 | 57개 |
| Secure Access | 개인 사용자 VPN 연결 상태 확인, 운영 화면 접근 성공 보고 |

위 수치는 교육용 데이터베이스의 특정 검증 시점 누적값이며, 실제 금융 거래 실적이나 처리량 벤치마크가 아닙니다.

## 팀 프로젝트 범위와 개인 기여도

| 구분 | 확인된 범위 | 표기 기준 |
|---|---|---|
| 팀 작업 | VPC·Subnet·Peering·라우팅, 앱 서버와 Private ALB 구성, DB 연결 | 최종 발표자료와 실습 캡처로 환경과 상태를 확인. 개인별 구현 담당은 특정하지 않음 |
| 팀 작업 | Bastion·Secure Access·ACG 접근 경로 구성, 서비스 연동 오류 점검, 핀테크 통합 검증 | 공동 실습 결과로 표시. 단독 설계·구축 성과로 주장하지 않음 |
| 본인 수행 확인 | 개인 Secure Access 연결 성공 확인 | 사용자가 확인한 수행 범위와 개인 연결 상태 캡처에 근거. 정책 전체 구현이나 5명 동시 접속 검증으로 확대하지 않음 |
| 제공받은 구성요소 | 은행 애플리케이션과 교육용 데이터 | 강사 제공 자료. 자체 앱 개발 성과에서 제외 |

새 Private 서버의 실제 요청 처리까지 확인한 점이 실습 성과입니다. 기존 Target 제거 완료, 동시 접속 성능, DB 고가용성·암호화·TLS 적용은 그 성과에 포함하지 않습니다.

개인 기여는 연결 상태 화면과 사용자 확인으로 뒷받침되는 범위만 기재했습니다. 개인별 담당 기록이 없는 Peering·라우팅·서버·정책 구성은 팀 성과로 유지합니다. 이 저장소는 해당 작업을 단독으로 설계·구축했다는 증거로 제시하지 않습니다.

## 직접 실행하는 검증 예제

실습 기록을 읽는 데서 나아가, 정상 상태 확인과 실제 요청 처리를 따로 검사하는 작은 [Python 예제](examples/validation/README.md)를 공개용으로 추가했습니다. 외부 패키지 없이 로컬 모의 서버에서 정상 응답과 장애 응답을 확인합니다.

```sh
python3 -m unittest discover -s examples/validation -p 'test_*.py' -v
```

예제와 자동 검사는 이번 포트폴리오 보완 과정에서 새로 작성한 자료입니다. 강사 제공 앱을 포함하지 않으며, 당시 NCP 실습의 재실행·성능 측정·자동 배포를 구현한 자료가 아닙니다. [문제 해결 기록](docs/troubleshooting.md)과 함께 보면 Health Check 성공만으로 서비스 전체의 정상 동작을 단정할 수 없는 이유를 확인할 수 있습니다.

## 문서

- [인프라 구성 및 접근 흐름](docs/architecture.md)
- [문제 해결 기록](docs/troubleshooting.md)
- [검증 결과 및 한계](docs/validation.md)
- [공개 자료 출처와 제외 항목](docs/evidence.md)

## 프로젝트 범위와 보안

- 교육 과정에서 제공받은 애플리케이션을 사용한 팀 단위 인프라 실습입니다. 제공된 앱의 개발을 본 저장소의 자체 개발 성과로 주장하지 않습니다.
- 강사 제공 소스코드, 원본 CSV, 원본 발표자료와 콘솔 캡처는 배포 권한 및 민감정보 문제로 포함하지 않습니다.
- 공개 캡처는 확인한 원본 중 필요한 화면만 선택하여 민감 영역의 픽셀을 제거하고 새 PNG로 저장한 파생 자료입니다. 원본 파일은 Git 작업 사본과 이력에 넣지 않습니다.
- 실제 IP, 도메인, 계정, 접속키, 인증정보, 리소스 ID, 개인별 고객 기록은 공개하지 않습니다.
- 앱 ACG 원본에는 ICMP 전체 대역 허용 규칙도 있었습니다. 접근 경로 분리는 확인했지만 최소 권한 구성이 완성되었다고 주장하지 않습니다.
- 실제 금융 운영 환경에 필요한 고가용성, 스토리지 암호화, TLS 등은 이 실습에서 적용되지 않았습니다. 기존 서버를 Target에서 완전히 제외한 상태 및 5명 동시 VPN 접속은 확인되지 않았습니다.

본 저장소는 인프라 구축·검증 기록과 합성 응답을 사용하는 로컬 검증 예제를 담은 포트폴리오입니다. 실제 은행 애플리케이션은 배포하지 않습니다.
