# KubeScent 그래프 모델

Process·File·Network를 중심으로 관측 사실과 Kubernetes 구성, 권한, 원본 필드의 연결을 정리한 **설계 2.1** 문서입니다. 기존 인터랙티브 그림을 저장소 안으로 가져왔으며, 27개 노드 종류와 다섯 개 뷰로 구성했습니다.

- [인터랙티브 그래프 HTML](https://raw.githubusercontent.com/wiki/gs-kikim/kubesent/model/graph-model.html)
- [전체 노드의 필드·식별 키·관계 조건](https://github.com/gs-kikim/kubesent/wiki/nodes-and-edges)
- [모델 원본 JSON](https://raw.githubusercontent.com/wiki/gs-kikim/kubesent/model/graph-model.json)
- [실제 Neo4j 스크린샷과 검증 결과](https://github.com/gs-kikim/kubesent/wiki/runtime-permissions)

GitHub 파일 화면에서는 HTML의 JavaScript가 실행되지 않습니다. Wiki 저장소(`https://github.com/gs-kikim/kubesent.wiki.git`)를 clone한 뒤 `model/graph-model.html`을 브라우저로 열어주세요. 별도 서버나 외부 라이브러리가 필요하지 않습니다. GitHub에서는 아래 SVG와 노드 설명 Markdown을 바로 볼 수 있습니다.

## 컨텍스트 (Background)

Datadog 이벤트 하나에는 실행 주체, 파일, 네트워크 주소, 컨테이너 정보와 수집 규칙이 함께 들어올 수 있습니다. 이 값을 몇 개 속성으로만 줄이면 부모 프로세스나 실행 당시 문맥을 잃습니다. 반대로 모든 필드를 관계로 만들면 주소가 같다는 이유로 다른 워크로드를 연결하는 문제가 생깁니다.

모델은 원본 보존과 의미별 연결을 분리합니다. 수신한 값은 출처·경로·타입을 유지하고, 프로세스나 파일의 동일성을 확인했을 때 공유 노드로 연결하는 것이 목표입니다. 식별 근거가 부족하면 문맥을 남기고 병합을 보류합니다.

| 구분 | 의미 |
|---|---|
| observed | 센서에서 받은 관측 사실입니다. 공격 성공을 뜻하지 않습니다. |
| candidate | Kubernetes 구성상 가능한 연결입니다. 실제 실행 여부는 미확인입니다. |
| derived | 식별·시간·출처를 대조해 계산한 연결입니다. 근거를 남겨야 합니다. |
| context | 사건 당시 값의 묶음입니다. 다른 사건과 동일한 엔터티라고 확정하지 않습니다. |
| snapshot | 특정 수집 시점의 구성입니다. 연속적인 과거 상태와 다릅니다. |

## 직관 (Intuition Before Details)

**사건 기록을 남기고, 확인할 수 있는 근거만으로 실행 주체와 권한을 연결합니다.** 영수증을 원본 그대로 보관하면서 거래 내역과 계정 정보를 연결하는 것과 같습니다. 같은 이름이나 같은 숫자가 나왔다는 이유만으로 같은 대상을 뜻하지는 않습니다.

실측 실험에서는 40개 행동으로 exec 40건, open 217건, connect 2건을 수집했습니다. 원본 이벤트는 259건이지만 대표 조회는 40개 증거를 사용하고, 전체 권한 그래프는 134개 노드로 나타납니다. **노드 종류 27개, 수신 레코드 259개, 조회 결과 노드 134개는 서로 다른 집계입니다.**

## 현재 구현과 설계의 경계

| 범위 | 현재 상태 |
|---|---|
| Go CLI | Kubernetes 구성 평가, exec/open/connect 정규화, Evidence·Process·File·IPAddress 적재를 지원합니다. |
| 실험용 Python 도구 | RawRecord의 이벤트 JSON 보존, Network·통합 Endpoint, Service와 backend 연결, 권한 경로 검증을 추가합니다. |
| 실측 검증 | 40개 대표 증거에서 PermissionSet까지 연결하고 호출 측·목적지 측 권한을 구분했습니다. |
| 문맥·원본 전체 모델 | ProcessContext·FileContext·Projection·FieldValue 등은 전체 모델의 설계입니다. 현재 모든 입력 필드가 이 구조로 분해돼 적재되지는 않습니다. |
| 메트릭·로그·trace 통합 | MetricSeries·MetricBatch·LogRecord·Span·DNSObservation 등의 공통 연결 계약을 제안합니다. 이번 실측 검증 대상은 아닙니다. |
| 안정적인 공유 식별 | boot·namespace·수명 근거를 사용하는 설계입니다. 현재 Process·File은 증거별로 구분합니다. |

HTML은 **노드 종류를 설명하는 설계 뷰어**입니다. Neo4j 접속이나 실시간 조회를 수행하지 않습니다. 실제 DB 화면은 [실측 문서](https://github.com/gs-kikim/kubesent/wiki/runtime-permissions)에서 확인합니다.

## 다섯 가지 뷰

| 뷰 | 읽는 목적 |
|---|---|
| Process·File·Network | 실행 주체와 파일·네트워크 관측의 기본 연결을 봅니다. |
| 문맥과 식별 | 당시 문맥을 보존하고 공유 Process·File로 연결하는 조건을 봅니다. |
| Kubernetes | 구성에서 실행 환경·주체·권한과 공격 후보 관계를 찾습니다. |
| 지표·로그·Trace | 관측 구간과 자산·서비스를 연결하는 확장 설계를 봅니다. |
| 원본·규칙·Coverage | 원본, 변환 버전, 필드 표현과 수집 상태를 추적합니다. |

원이나 화살표를 클릭하면 오른쪽에서 필드·식별 키·생성 조건을 읽을 수 있습니다. Tab으로 이동한 뒤 Enter 또는 Space로 선택할 수도 있습니다. SVG 다운로드는 각 뷰의 그림을 저장합니다.

![Process·File·Network 중심 설계](https://raw.githubusercontent.com/wiki/gs-kikim/kubesent/model/graph-model-runtime.svg)

## 런타임 노드와 필드

| 노드 | 주요 입력·값 | 연결할 때 확인할 점 |
|---|---|---|
| Evidence | date, evt, agent, container ID | 이벤트 출처·유형·시각·규칙과 원본 참조를 남깁니다. |
| Process | PID, fork/exec 시각, 실행 파일·credentials 문맥 | PID만으로 병합하지 않습니다. node·boot·PID namespace·수명 근거가 필요합니다. |
| File | path, inode, mount ID 및 파일 문맥 | 같은 path가 같은 파일이라는 뜻은 아닙니다. mount·namespace·inode 수명을 확인합니다. |
| Network | connect 관측, 결과·시각·프로토콜 또는 수집 구간 | 연결 시도와 집계 통계를 같은 사건으로 섞지 않습니다. |
| Endpoint | 주소, 포트, 전송 프로토콜, source/destination 역할 | 클러스터·네트워크 범위와 시각을 구분합니다. 없는 source 주소를 만들어 채우지 않습니다. |

`Evidence → ACTOR → Process`에서 사건의 주체를 찾습니다. 파일은 `FILE_OPEN` 또는 `EXECUTED_FILE`로, 네트워크는 `INITIATED → Network → DESTINATION_ENDPOINT → Endpoint`로 이어집니다. 그림의 점선은 식별 조건을 확인한 뒤 만드는 파생 관계이며, 현재 구현이 모든 조건을 충족한다는 표시가 아닙니다.

## Endpoint와 Service

관측 주소와 구성 주소는 모두 `Endpoint`라는 노드 종류를 사용합니다. 개별 주소는 다음처럼 구분합니다.

| 역할 | 출처·식별 범위 |
|---|---|
| 관측 목적지 | Datadog 이벤트 범위의 key, source=datadog, endpoint_kind=observed_destination |
| Kubernetes backend | EndpointSlice UID·index·포트·프로토콜과 구성 snapshot |
| Kubernetes Service | cluster·snapshot·Service UID·resourceVersion |
| telemetry 뷰의 논리 Service | 계측 출처·환경·검증된 서비스 식별자 |

APM 서비스 이름과 Kubernetes Service 이름이 같다고 병합하지 않습니다. Service IP와 Pod IP도 별도 Endpoint로 유지합니다.

```mermaid
flowchart LR
  P[Process] -->|INITIATED| N[Network]
  N -->|DESTINATION_ENDPOINT| E[Endpoint: Service IP]
  E -->|RESOLVES_TO| S[Kubernetes Service]
  S -->|HAS_BACKEND| B[Endpoint: Pod IP]
  B -->|구성상 backend| C[Container]
  C -->|ServiceAccount 지정| I[Identity]
  I -->|PERMISSION_DISCOVER| R[PermissionSet]
```

이 Service 매핑은 실험용 도구에서 검증한 연결입니다. 기본 HTML의 runtime 뷰는 노드 종류를 한 번씩 표시하므로 같은 Endpoint 종류의 Service 주소·Pod 주소를 별도 원으로 펼치지는 않습니다. 두 인스턴스를 함께 보는 실제 화면은 [대표 Neo4j 그래프](https://github.com/gs-kikim/kubesent/wiki/runtime-permissions)에 있습니다.

`RESOLVES_TO`는 Service clusterIP·포트·프로토콜을 확인합니다. `HAS_BACKEND`는 EndpointSlice의 Service 소유 UID와 포트 등을 확인한 구성 관계입니다. 이 관계만으로 실제 요청을 받은 Pod를 확정하지 않습니다.

## Kubernetes와 PermissionSet

![Kubernetes 구성과 권한 후보 관계](https://raw.githubusercontent.com/wiki/gs-kikim/kubesent/model/graph-model-kubernetes.svg)

프로세스의 full container ID를 EntityInterval과 대조하고, 해당 snapshot의 Container를 찾습니다. 실행 컨테이너에서 Identity와 PermissionSet으로 이어지는 경로와, 네트워크 목적지의 컨테이너에서 Identity와 PermissionSet으로 이어지는 경로를 따로 읽습니다. 호출이 권한을 전달한다는 뜻은 아닙니다.

현재 관계 이름 `IDENTITY_ASSUME`는 ServiceAccount 지정에 사용되며 실제 가장 성공을 뜻하지 않습니다. `ENDPOINT_EXPLOIT`도 EndpointSlice backend 매핑에 쓰이는 경우가 있어 취약점 악용으로 단정하면 안 됩니다. 관계의 `condition`과 출처를 함께 확인합니다. 최신 구성을 과거 사건의 확정된 상태로 취급하지 않습니다.

## 원본과 추가 필드 보존 설계

RawRecord는 원본, Receipt는 수신, Projection은 버전이 고정된 변환, FieldValue는 원본 경로·타입·값 표현을 담당합니다. 알려진 필드는 의미별 문맥으로 연결하고, 모르는 필드도 원본 위치를 보존해 이후 재해석할 수 있도록 설계합니다. 민감 값은 제한된 참조와 마스킹 상태를 구분해야 합니다.

현재 실험은 decoded 이벤트 JSON을 RawRecord에 보존합니다. HTTP 원본 압축 바이트 보존, 모든 필드의 FieldValue 분해, 제한된 저장소와 접근 제어까지 구현한 것은 아닙니다. 센서의 필터·sampling·redaction·전송 누락으로 수신하지 못한 값을 복원하는 설계도 아닙니다.
