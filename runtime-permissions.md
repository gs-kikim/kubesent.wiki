# Datadog 런타임 이벤트에서 Kubernetes 권한까지 추적하기

파일을 연 프로세스와 네트워크 연결 목적지에서 출발해 Kubernetes 실행 주체와 `PermissionSet`까지 연결한 실험입니다. 기존 Lima 실습 환경에서 40개 행동을 재현하고 Datadog 이벤트 259건을 수집했습니다. 아래 이미지는 저장된 데이터를 실제 Neo4j Browser에서 조회해 촬영한 화면입니다.

![파일·프로세스·Endpoint에서 호출 측과 목적지 측 권한으로 이어지는 Neo4j 그래프](https://raw.githubusercontent.com/wiki/gs-kikim/kubesent/images/runtime-permissions-detail.png)

대표 화면은 파일 읽기와 HTTP 연결 두 사건을 함께 조회한 **19개 노드·22개 관계**입니다. 명령 실행부터 이벤트 수집까지 수행한 시점은 `2026-11-03T14:56:38Z`이며, 스크린샷은 이 실행의 데이터를 다시 조회한 결과입니다. 화면의 배치는 Neo4j의 자동 배치에 따라 달라질 수 있습니다.

관계 수는 쿼리가 반환한 고유 관계 기준입니다. Neo4j Browser 화면에는 반환된 노드 사이의 `OBSERVED_IN`, `OBSERVES` 관계가 추가로 보이므로 오른쪽 범례의 합계와 다를 수 있습니다. `Candidate`는 구성 노드에 함께 붙은 공통 라벨이며 별도 테스트 노드가 아닙니다.

## 컨텍스트 (Background)

Datadog 런타임 이벤트로는 어떤 프로세스가 어느 파일을 열고 어느 주소로 연결을 시도했는지 확인할 수 있습니다. 해당 프로세스의 Kubernetes 권한을 알아보려면 컨테이너와 ServiceAccount, RoleBinding, Role 규칙을 추가로 확인해야 합니다.

이 실험은 두 출처를 구분해서 연결합니다. Datadog 이벤트는 `Evidence`, `Process`, `File`, `Network`, 관측 목적지 `Endpoint`를 구성합니다. Kubernetes API의 구성 정보는 `EntityInterval`, `Container`, `Identity`, `PermissionSet`, `Service`, backend `Endpoint`를 구성합니다. 테스트 관리용 `AttackScenario` 노드는 만들지 않습니다.


| 노드                | 담는 값과 의미                                        | 출처                       |
| ----------------- | ----------------------------------------------- | ------------------------ |
| Evidence          | 이벤트 ID, 종류, 시각, 규칙 ID, 결과, container ID         | Datadog 이벤트를 저장한 증거 노드   |
| Process           | PID, fork/exec 시각, 증거별 식별 상태                    | Datadog process 필드       |
| File              | path, inode, mount ID                           | Datadog file 필드          |
| Network           | connect 관측 종류, 시각, 결과                           | Datadog 연결 이벤트           |
| Endpoint: 관측 목적지  | 주소, 포트, 프로토콜, destination 역할                    | Datadog connect 필드       |
| EntityInterval    | full container ID, Pod UID, 컨테이너 이름, 시작 시각      | Kubernetes Pod status    |
| Container         | Pod UID, namespace, 컨테이너 이름                     | Kubernetes Pod spec      |
| Identity          | ServiceAccount 이름과 namespace                    | Kubernetes 구성            |
| PermissionSet     | Binding 이름, Role 참조, rules\_json                | Kubernetes RBAC          |
| Service           | UID, namespace, 이름, cluster IP, resourceVersion | Kubernetes Service       |
| Endpoint: backend | 주소 목록, 포트, 프로토콜, ready 상태                       | Kubernetes EndpointSlice |


현재 Go CLI는 구성 평가와 기본 이벤트 적재를 담당합니다. `Network`, 통합 `Endpoint`, `Service` 연결과 아래 검증은 [실험용 Python 도구](https://github.com/gs-kikim/kubesent/blob/main/lab/attack/README.md)가 추가합니다. Go CLI만 실행하면 이 화면의 모든 노드가 자동으로 만들어지는 것은 아닙니다.

## 직관 (Intuition Before Details)

**활동 기록에서 출발해 실행 환경의 권한표까지 따라갑니다.** 출입 기록과 사원 권한표를 연결하는 것과 같습니다. 파일에 접근했다는 기록과 ConfigMap을 만들 수 있다는 권한은 함께 볼 수 있지만, 그 권한을 실제 사용했다고 판단하려면 추가 증거가 필요합니다.

40개 행동에서 이벤트가 259건 나온 이유는 한 명령이 실행 파일뿐 아니라 라이브러리와 설정 파일도 열기 때문입니다. 전체 이벤트는 exec 40건, open 217건, connect 2건입니다. 대표 그래프는 파일 읽기와 HTTP 연결에 해당하는 이벤트를 골라 연결 구조가 보이도록 했습니다.

## 그래프를 읽는 순서

먼저 File에서 `FILE_OPEN`을 거슬러 Process를 찾습니다. `ACTOR`로 연결된 Evidence에서 관측 시각과 규칙, 결과를 확인할 수 있습니다. Process는 `RUNS_IN`으로 EntityInterval에 연결되고, `SNAPSHOT_OF`를 거슬러 해당 구성의 Container를 찾습니다. 이후 `IDENTITY_ASSUME → Identity → PERMISSION_DISCOVER → PermissionSet`을 따라 권한 규칙을 읽습니다.

네트워크는 `Process → INITIATED → Network → DESTINATION_ENDPOINT → Endpoint`로 읽습니다. 여기까지는 Datadog에서 관측한 연결 시도입니다. Service와 목적지 권한은 다음 구성 관계를 추가로 따라갑니다.

```mermaid
flowchart LR
  P[Process] -->|FILE_OPEN| F[File]
  P -->|RUNS_IN| I[EntityInterval]
  C[호출 Container] -->|SNAPSHOT_OF| I
  C -->|IDENTITY_ASSUME| A[Identity: lab-client]
  A -->|PERMISSION_DISCOVER| R[호출 PermissionSet]
  P -->|INITIATED| N[Network]
  N -->|DESTINATION_ENDPOINT| E[Endpoint: Service IP]
  E -->|RESOLVES_TO| S[Service: lab-server]
  S -->|HAS_BACKEND| B[Endpoint: Pod IP]
  B -->|ENDPOINT_EXPLOIT: 구성 매핑| D[목적지 Container]
  D -->|IDENTITY_ASSUME| U[Identity: default]
  U -->|PERMISSION_DISCOVER| T[목적지 PermissionSet]
```

`IDENTITY_ASSUME`는 기존 모델의 관계 이름이며 여기서는 ServiceAccount 지정 관계를 뜻합니다. 토큰 사용이나 가장 성공을 관측했다는 의미가 아닙니다. `ENDPOINT_EXPLOIT`도 이번 조회에서는 `slice_backend_mapping` 조건의 구성 관계만 사용하며, 취약점 악용 사실을 뜻하지 않습니다.

## Endpoint를 통일해도 Service IP와 Pod IP는 구분합니다

이전의 `NetworkEndpoint`와 `Endpoint`를 하나의 `Endpoint` 노드 종류로 통일했습니다. 출처는 관측 목적지의 `source=datadog`와 backend의 `source=EndpointSlice`로 구분합니다. 관측 목적지에는 `endpoint_kind=observed_destination`도 남깁니다.

이번 실습의 Service 주소는 `10.96.52.243:8080`, 구성된 Pod 주소는 `10.244.0.5:8080`입니다. 두 주소는 같은 포트를 사용하지만 서로 다른 노드입니다.


| 연결                           | 확인한 조건                                                       |
| ---------------------------- | ------------------------------------------------------------ |
| 관측 Endpoint → Service        | cluster IP, 포트, 프로토콜 일치                                      |
| Service → backend Endpoint   | namespace, Service 라벨, 소유 Service UID, 포트 이름·프로토콜 일치         |
| backend Endpoint → Container | EndpointSlice의 Pod targetRef UID와 구성 snapshot 일치             |
| Process → 실행 구성              | 이벤트와 EntityInterval의 full container ID 일치, 해당 snapshot 연결 존재 |


EndpointSlice의 resourceVersion이 실험 도중 변경되지 않았는지도 검사했습니다. 연결된 backend는 **구성상 가능한 대상**이며 실제 요청을 처리한 Pod를 확정하지 않습니다. `HAS_BACKEND.actual_request_backend_verified=false`로 이 한계를 남깁니다.

## 40개 시나리오와 권한 검증 결과

![40개 대표 증거의 전체 권한 경로를 조회한 Neo4j 화면](https://raw.githubusercontent.com/wiki/gs-kikim/kubesent/images/runtime-permissions-overview.png)

전체 화면은 40개 대표 증거의 **134개 노드·138개 관계**입니다. 259개 원본 이벤트를 모두 그린 화면과는 다릅니다.


| 검증 항목                           | 결과                           |
| ------------------------------- | ---------------------------- |
| ATT&amp;CK 행동 변형                | 18개 기법에 대응하는 시나리오 40개        |
| 명령 종료·기대 관측·정해진 증거 조건·그래프 검증    | 40/40 통과                     |
| 대표 증거 → PermissionSet 경로        | 40/40 통과                     |
| connect → Service → 구성된 backend | 2/2 통과                       |
| 원본 이벤트                          | exec 40, open 217, connect 2 |
| 권한 확인                           | Kubernetes auth can-i 6개 통과  |
| 잘못된 snapshot·없는 event ID        | 경로를 반환하지 않음                  |
| 잘못된 주소·포트·프로토콜·소유 Service UID   | 단위 테스트에서 연결하지 않음             |


여기서 통과는 시나리오마다 정해둔 증거 범위의 검증입니다. 파일 읽기는 대상 경로의 open을 확인하지만, 삭제·타임스탬프 변경 등 일부 행동은 도구의 exec를 대리 증거로 사용합니다. **40개 공격을 탐지했다는 결과가 아닙니다.** 각 시나리오의 검증 수준과 이벤트 수는 [공개용 결과 요약](https://raw.githubusercontent.com/wiki/gs-kikim/kubesent/runtime-permissions-results.json)에서 확인할 수 있습니다. 기법 이름과 버전은 [MITRE 공식 STIX에서 추출한 메타데이터](https://github.com/gs-kikim/kubesent/blob/main/lab/attack/mitre-techniques.json)를 참고합니다.

권한은 다음처럼 나뉩니다.


| 주체         | 요청                              | auth can-i 결과 |
| ---------- | ------------------------------- | ------------- |
| lab-client | ConfigMap create / get / delete | 모두 허용         |
| lab-client | Secret get                      | 거절            |
| lab-client | pods/exec create                | 거절            |
| default    | ConfigMap get                   | 거절            |


목적지의 default 계정에는 discovery 관련 PermissionSet 4개가 연결되며, 호출 측의 `lab-config-writer` 권한이 섞이지 않는 것을 검사했습니다. 실습 lab-server는 ServiceAccount 토큰 자동 마운트가 꺼져 있습니다. 구성상 권한과 자격 증명의 실제 제공·사용은 구분해야 합니다.