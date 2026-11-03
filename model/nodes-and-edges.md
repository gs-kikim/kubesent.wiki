# KubeScent 노드와 연결 설명

Process·File·Network를 실제 정점으로 표시한 설계 2.1입니다. 현재 Go 구현에 이 구조가 적재됐다는 뜻은 아닙니다.

[인터랙티브 그림](https://raw.githubusercontent.com/wiki/gs-kikim/kubesent/model/graph-model.html)에서 원과 화살표를 클릭하면 같은 설명을 볼 수 있습니다.

## 컨텍스트 (Background)

원 하나는 노드 종류를 나타냅니다. 하나의 Process가 여러 사건에서 공유될 수 있고, 각 사건 당시의 값은 ProcessContext에 남습니다. 그림의 자기 관계도 같은 종류의 다른 인스턴스를 연결할 수 있다는 뜻입니다.

## 직관 (Intuition Before Details)

행동의 주체는 Process, 대상 파일은 File, 통신 관측은 Network에 둡니다. 신원을 확인하지 못해도 ProcessContext와 FileContext를 보존합니다.

그림은 노드 종류와 설계상의 연결 조건을 설명합니다. 전체 구현 상태와 실측 범위는 [모델 정리](https://github.com/gs-kikim/kubesent/wiki/graph-model)와 [실측 검증](https://github.com/gs-kikim/kubesent/wiki/runtime-permissions)을 참고합니다.

## 핵심: Process · File · Network

점선은 문맥·식별 검증을 거쳐 만든 요약 관계입니다. 식별하지 못한 자료는 문맥 화면에 남습니다.

![핵심: Process · File · Network](https://raw.githubusercontent.com/wiki/gs-kikim/kubesent/model/graph-model-runtime.svg)

| 출발 | 관계 | 도착 | 생성 조건 |
|---|---|---|---|
| Evidence | ACTOR | Process | ACTOR_CONTEXT와 RESOLVES_TO가 모두 확인된 경우에만 생성합니다. 식별 후 파생 관계입니다. |
| Process | FILE_OPEN / EXECUTED_FILE | File | FileOperation의 종류와 주체·대상 identity를 확인합니다. 근거 Evidence와 projection을 간선에 둡니다. 식별 후 파생 관계입니다. |
| Process | INITIATED | Network | Network의 ACTOR_CONTEXT가 이 Process로 식별됐을 때 연결합니다. 성공한 연결만을 의미하지 않습니다. 식별 후 파생 관계입니다. |
| Network | SOURCE_ENDPOINT / DESTINATION_ENDPOINT | Endpoint | 원본의 source/destination 역할을 각각 보존합니다. 값이 없는 역할의 Endpoint는 만들지 않습니다. |
| Process | RUNS_IN | EntityInterval | 프로세스의 container ID·scope·시간 구간을 검증합니다. 식별 후 파생 관계입니다. |
| Evidence | OBSERVED_IN | EntityInterval | 수신한 container ID와 당시 실행 구간이 유일하게 대응해야 합니다. 식별 후 파생 관계입니다. |
| Container | SNAPSHOT_OF | EntityInterval | 구성 후보와 runtime ID·Pod UID·시점이 맞아야 합니다. 식별 후 파생 관계입니다. |

## 식별 전에도 문맥을 보존

원은 노드 종류입니다. 자기 자신으로 향한 선은 같은 종류의 다른 문맥 인스턴스에 대한 관계를 나타냅니다.

![식별 전에도 문맥을 보존](https://raw.githubusercontent.com/wiki/gs-kikim/kubesent/model/graph-model-context.svg)

| 출발 | 관계 | 도착 | 생성 조건 |
|---|---|---|---|
| Evidence | ACTOR_CONTEXT | ProcessContext | 원본 process 객체를 사건 당시 문맥으로 보존합니다. |
| ProcessContext | RESOLVES_TO | Process | node·boot·PID namespace·PID·fork 시각 의미를 검증한 경우만 병합합니다. 식별 후 파생 관계입니다. |
| ProcessContext | PARENT_CONTEXT / ANCESTOR_CONTEXT | ProcessContext | parent 및 각 ancestors 원소를 다른 ProcessContext로 남깁니다. 배열 순서를 직접 fork 관계로 바꾸지 않습니다. |
| FileOperation | ACTOR_CONTEXT | ProcessContext | 파일 동작의 행위자 문맥입니다. |
| FileOperation | TARGET_FILE / DESTINATION_FILE | FileContext | 접근 대상과 rename/link destination의 역할을 구분합니다. |
| ProcessContext | EXECUTABLE / INTERPRETER | FileContext | 그 시점의 실행 이미지·인터프리터 문맥입니다. 접근 대상 file과는 다른 인스턴스일 수 있습니다. |
| FileContext | RESOLVES_TO | File | host·boot·mount 범위·inode 세대를 확인한 경우만 동일 파일로 연결합니다. 식별 후 파생 관계입니다. |
| Network | ACTOR_CONTEXT | ProcessContext | 원본에서 확보한 네트워크 행위자의 프로세스 문맥입니다. |
| Network | SOURCE_ENDPOINT / DESTINATION_ENDPOINT | Endpoint | 주소·포트를 원본 역할에 맞춰 연결합니다. |

## Kubernetes 공격 후보와 실행 구간

첨부 이미지의 원형 관계 표현을 사용합니다. 관계 범위는 현재 프로젝트의 후보 9종이며 공격 성공을 뜻하지 않습니다.

![Kubernetes 공격 후보와 실행 구간](https://raw.githubusercontent.com/wiki/gs-kikim/kubesent/model/graph-model-kubernetes.svg)

| 출발 | 관계 | 도착 | 생성 조건 |
|---|---|---|---|
| Endpoint | ENDPOINT_EXPLOIT | Container | 구성상 네트워크 진입 후보입니다. 실제 도달성·취약점은 별도입니다. |
| Container | IDENTITY_ASSUME | Identity | Pod의 ServiceAccount 연결입니다. 토큰 가용성은 별도입니다. |
| Container | VOLUME_DISCOVER | Volume | 실제 volumeMounts에서 연결합니다. |
| Volume | TOKEN_STEAL | Identity | projected serviceAccountToken 원천을 확인한 후보입니다. |
| Identity | PERMISSION_DISCOVER | PermissionSet | Binding의 주체·범위에 맞는 권한 묶음입니다. |
| PermissionSet | POD_EXEC | Pod | pods/exec의 verb·namespace·resourceNames와 API 버전 조건을 평가합니다. |
| Node | POD_ATTACH | Pod | 해당 노드에 배치된 Pod입니다. |
| Pod | CONTAINER_ATTACH | Container | Pod 안의 regular/init/ephemeral 컨테이너 후보입니다. |
| Container | CE_PRIV_MOUNT | Node | privileged 설정에 따른 노드 접근 후보입니다. 실제 탈출 성공은 별도입니다. |
| Container | SNAPSHOT_OF | EntityInterval | 전체 container ID·Pod UID·시간으로 구성과 실행을 연결합니다. 식별 후 파생 관계입니다. |

## 메트릭 · 로그 · trace와의 연결

시간·자산·ID가 맞는 경우만 연결합니다. 같은 시간의 지표 증가를 공격의 원인이나 결과로 단정하지 않습니다.

![메트릭 · 로그 · trace와의 연결](https://raw.githubusercontent.com/wiki/gs-kikim/kubesent/model/graph-model-telemetry.svg)

| 출발 | 관계 | 도착 | 생성 조건 |
|---|---|---|---|
| MetricBatch | FOR_SERIES | MetricSeries | name·type·resource scope·tag 집합이 같은 시계열을 참조합니다. |
| MetricBatch | ABOUT | EntityInterval | container identity와 측정 구간이 맞을 때만 해당 실행 구간의 지표로 연결합니다. 식별 후 파생 관계입니다. |
| LogRecord | OBSERVED_IN | EntityInterval | 로그에 제공된 container identity와 시점을 확인합니다. 식별 후 파생 관계입니다. |
| LogRecord | CORRELATES_WITH | Span | source/tenant 범위가 맞는 trace/span ID를 확인합니다. 관계에 method와 근거를 둡니다. 식별 후 파생 관계입니다. |
| Span | ABOUT | Service | 계측 source·환경·서비스 identity의 범위를 확인합니다. 식별 후 파생 관계입니다. |
| Network | ABOUT | Service | Endpoint와 서비스 인벤토리의 시간별 대응이 유일할 때 연결합니다. IP·service tag만으로 확정하지 않습니다. 식별 후 파생 관계입니다. |
| Network | SOURCE_ENDPOINT / DESTINATION_ENDPOINT | Endpoint | 송신·수신 역할을 구분합니다. |

## 원본 · 전체 필드 · 규칙의 근거

의미 정점은 Projection에서 생성합니다. 이 화면의 HAS_CONTEXT에는 ProcessContext·FileOperation·Network 등도 포함됩니다.

![원본 · 전체 필드 · 규칙의 근거](https://raw.githubusercontent.com/wiki/gs-kikim/kubesent/model/graph-model-provenance.svg)

| 출발 | 관계 | 도착 | 생성 조건 |
|---|---|---|---|
| Evidence | BACKED_BY | RawRecord | 원본 bytes를 읽을 위치와 batch 내 locator를 보존합니다. |
| Evidence | RECEIVED_AS | Receipt | 수신·재수신 기록을 남깁니다. 동일 bytes를 동일 syscall로 단정하지 않습니다. |
| Evidence | HAS_PROJECTION | Projection | decoder·model·redaction version마다 불변 revision을 만듭니다. |
| Projection | HAS_FIELD | FieldValue | 모든 namespace·JSON Pointer를 보존합니다. 제한 값은 상태와 참조를 남깁니다. |
| Projection | HAS_CONTEXT | RuleMatch | 해당 출력의 정책·규칙 매칭 문맥을 연결합니다. |
| Projection | HAS_CONTEXT | SensorContext | 당시 Agent와 플랫폼 문맥을 연결합니다. |
| CollectionCoverage | COVERS | EntityInterval | 해당 센서 설정이 실행 구간에 적용되는 범위를 기록합니다. 개별 이벤트 무손실을 뜻하지 않습니다. |

## 각 노드가 저장하는 값

키는 설계상의 식별 계약입니다. source에서 없는 값을 만들어 채우지 않으며, 표에 없는 추가 필드는 FieldValue로 보존합니다.

### Process

여러 사건이 공유하는 하나의 프로세스 lifetime

**식별 키:** source + node/host + boot + PID namespace + PID + fork_time

| 값 | 의미 |
|---|---|
| `process_key` | 검증된 lifetime 식별자 |
| `pid / pid_namespace` | PID와 그 숫자가 유효한 namespace |
| `node_uid / host_id / boot_id` | 실행 호스트와 부팅 구간 |
| `fork_time` | 프로세스 시작 근거 |
| `identity_status` | 검증됨·미해결·충돌 상태 |

실행 파일·인자·권한은 시점마다 바뀔 수 있어 ProcessContext에 둡니다. PID만 같다고 합치지 않습니다.

### File

여러 관측이 가리키는 동일한 파일 객체

**식별 키:** host + boot + mount scope + inode + generation

| 값 | 의미 |
|---|---|
| `file_key` | 파일 객체 식별자 |
| `host_id / boot_id` | 파일을 관측한 호스트 범위 |
| `mount_scope / inode` | mount 범위와 inode |
| `generation` | inode 재사용·파일 교체를 구분할 근거 |
| `identity_status` | 동일 파일로 병합할 수 있는지 |

경로·mode·소유권·hash는 당시 FileContext에 둡니다. 경로만 같으면 같은 File이라고 보지 않습니다.

### Network

한 번의 네트워크 동작 또는 한 수집 구간의 연결 관측

**식별 키:** projection_id + source_path + observation_index

| 값 | 의미 |
|---|---|
| `network_key` | 관측 식별자 |
| `observation_kind` | runtime_connect / bind / accept / connection_window 등 |
| `protocol / direction` | TCP·UDP 등 프로토콜과 관측 방향 |
| `event_time / window_start / window_end` | 단일 사건 시각 또는 집계 구간 |
| `bytes / packets / retransmits / rtt` | 실제 payload에 있을 때만 보존하는 통계 |
| `outcome` | 원본이 보고한 결과. 최종 HTTP 결과와 별개 |
| `evidence_id / projection_id / source_paths` | 원본과 변환 버전의 근거 |

Network는 서브넷이나 IP 주소 노드가 아닙니다. 접속 시도와 flow 집계를 observation_kind로 구분하고 임의로 합치지 않습니다.

### Evidence

한 수신 레코드의 출처와 시각

**식별 키:** source scope + 논리적 수신 레코드 ID

| 값 | 의미 |
|---|---|
| `evidence_id` | Receipt와 record locator 기반 ID; 검증된 재전송만 공유 |
| `source_kind / event_type` | runtime_security, metric, log 등 출처·유형 |
| `event_time / received_at` | 발생 시각과 수신 시각 |
| `raw_locator` | batch 안에서 이 레코드의 위치 |
| `resolution_status` | 자산 연결 상태 |

Evidence 한 개를 syscall 한 번으로 단정하지 않습니다. 규칙별 출력은 별도 수신 레코드일 수 있습니다.

### EntityInterval

컨테이너의 한 실행 구간

**식별 키:** cluster + node + Pod UID + runtime + full container ID

| 값 | 의미 |
|---|---|
| `cluster_id / node_uid` | 클러스터·노드 범위 |
| `pod_uid / container_name` | Pod 인스턴스와 컨테이너 이름 |
| `runtime / container_id` | runtime과 전체 ID |
| `valid_from / valid_to` | 시작·종료 시각과 그 출처 |

같은 Pod 이름이어도 재생성·재시작하면 다른 구간입니다.

### ProcessContext

수신 이벤트에 담긴 당시 프로세스 문맥

**식별 키:** projection_id + source_path

| 값 | 의미 |
|---|---|
| `pid / ppid / tid` | 보고된 PID·부모 PID·thread ID |
| `fork_time / exec_time / exit_time` | 원본의 시간 정보 |
| `comm / executable / interpreter` | 프로그램 이름과 실행 이미지 문맥 |
| `credentials / user_session` | UID/EUID·capability·SSH/K8s session 문맥 |
| `args / envs` | 순서·마스킹 상태와 제한된 원본 참조 |
| `parent / ancestors / truncation` | 보고된 계보와 누락·잘림 정보 |

parent와 ancestors도 각각 ProcessContext입니다. 이를 직접 fork 관측이라고 취급하지 않습니다.

### FileContext

사건 당시 관측한 파일 값

**식별 키:** projection_id + source_path

| 값 | 의미 |
|---|---|
| `path / name` | 관측 시점의 경로와 파일명 |
| `inode / mount_id / filesystem` | 원본 파일 식별 문맥 |
| `mode / uid / gid / flags` | 권한·소유자·접근 의도 |
| `timestamps / hashes / hash_state` | 파일 시각·hash와 계산 상태 |
| `mount / package / metadata` | mount 원천·패키지·파일 부가 정보 |
| `path_resolution_error` | 경로 해석 실패와 불완전성 |

실행 파일과 접근 대상 파일은 서로 다른 역할의 FileContext입니다.

### FileOperation

open·exec·rename 등 파일 관련 동작

**식별 키:** projection_id + operation source_path

| 값 | 의미 |
|---|---|
| `operation_kind` | open / exec / rename 등 |
| `event_time / outcome` | 원본 동작 시각과 결과 |
| `flags` | 원본에서 확보한 접근 플래그 |
| `evidence_id / source_paths` | 동작의 근거 |

rename의 destination은 별도 FileContext로 연결합니다. open 성공만으로 파일 내용 읽기 성공을 확정하지 않습니다.

### Projection

모델·decoder·마스킹 버전별 변환 결과

**식별 키:** evidence_id + decoder/model/redaction version

| 값 | 의미 |
|---|---|
| `projection_id` | 불변 변환 revision |
| `decoder_version / model_version / redaction_version` | 재현에 필요한 버전 |
| `generic_status / semantic_status` | 전체 필드 보존과 의미 해석의 진행 상태 |
| `field_count / errors` | 처리 계수와 오류 |

추가 원본 필드는 FieldValue로 보존합니다.

### FieldValue

모든 수신 필드의 검색 가능한 표현

**식별 키:** projection_id + namespace + JSON Pointer

| 값 | 의미 |
|---|---|
| `json_pointer / namespace` | 원본 경로와 payload/envelope/collector 구분 |
| `json_type / presence` | 타입·null·빈 값·필드 존재 상태 |
| `value_text / value_bool / value_number_text` | 분류 후 공개 가능한 값; 숫자 정밀도 보존 |
| `value_state / restricted_ref` | 민감 값의 제한 상태와 원본 참조 |
| `length / index` | 객체·배열 크기와 항목 순서 |

처음 보는 필드도 버리지 않습니다. 비밀 원문은 일반 그래프 속성에 넣지 않습니다.

### RawRecord

불변 원본 bytes를 가리키는 메타데이터

**식별 키:** storage scope + immutable artifact ID

| 값 | 의미 |
|---|---|
| `raw_ref / digest` | 불변 저장 위치와 내용 해시 |
| `media_type / encoding / schema` | JSON·protobuf·압축 정보 |
| `retention_state / encryption_ref` | 보관 상태와 암호화 참조 |

그래프에 원문 비밀 값을 복사하지 않습니다. 해시가 같다는 사실과 같은 사건이라는 판단을 구분합니다.

### Receipt

수신할 때마다 남기는 전송 기록

**식별 키:** collector가 발급한 receipt_id

| 값 | 의미 |
|---|---|
| `received_at / source_instance` | 수신 시각과 송신 센서 |
| `transport_id / batch_id` | 확보 가능한 전송 식별자 |
| `retry_evidence` | 재전송으로 판단한 근거 |

추가 원본 필드는 FieldValue로 보존합니다.

### RuleMatch

이 레코드를 선택한 규칙과 정책

**식별 키:** evidence_id + matching source_path

| 값 | 의미 |
|---|---|
| `rule_id / original_rule_id / rule_version` | 규칙 ID와 원본 ID·버전 |
| `policy_name / policy_version` | 배포 정책 문맥 |
| `matched_rules / action_results` | 추가 매칭과 실제 대응 결과 |
| `restricted_expression_ref` | 식·변수·매칭 세부 내용의 제한 참조 |

규칙 매칭은 공격 성공이나 대응 action 성공과 같지 않습니다.

### SensorContext

이 레코드를 만든 Agent의 상태 문맥

**식별 키:** projection_id + source_path

| 값 | 의미 |
|---|---|
| `agent_version / origin` | 버전과 collector 출처 |
| `os / arch / kernel / distribution` | 실행 플랫폼 |
| `source_instance / signature` | 센서 범위와 원본 서명 필드 |

sensor instance와 boot ID 등 보강 필드는 원본과 출처를 구분합니다.

### CollectionCoverage

어떤 구간에 무엇을 관측했는지

**식별 키:** source + scope + interval + config revision

| 값 | 의미 |
|---|---|
| `enabled_types / policies` | 활성 이벤트·metric·정책 범위 |
| `valid_from / valid_to` | 적용 구간 |
| `sampling / rate_limit / drops` | 관측 제약과 계수별 범위 |
| `state / gap_reason` | enabled·disabled·unknown·공백 사유 |

COVERS가 있어도 개별 사건의 무손실을 보장하지 않습니다.

### MetricSeries

이름·종류·자산·tag 집합이 같은 시계열

**식별 키:** source scope + name/type + resource scope + canonical tag multiset

| 값 | 의미 |
|---|---|
| `name / type / unit` | metric 이름·gauge/count/rate 등·단위 |
| `resources / tags` | 자산과 원래 tag 집합 |
| `interval / schema_revision` | 집계 간격과 의미 변경 버전 |

metric 이름을 관계 타입으로 만들지 않습니다. 서로 다른 tag 집합은 별도 series일 수 있습니다.

### MetricBatch

수신한 측정값 묶음

**식별 키:** projection_id + source_path

| 값 | 의미 |
|---|---|
| `points` | timestamp/value 쌍과 원래 순서 |
| `window / interval` | 원본 시간 창 |
| `sketch / distribution` | 분포형 payload일 때 그 원형·참조 |
| `source_paths / evidence_id` | 수신 batch의 근거 |

평균만 남기지 않습니다. binary payload는 schema별 decoder가 필요합니다.

### LogRecord

한 로그 레코드의 관측

**식별 키:** projection_id + record locator

| 값 | 의미 |
|---|---|
| `timestamp / message` | 로그 시각과 공개 가능한 본문·제한 참조 |
| `service / source / status / tags` | 로그 문맥 |
| `trace_id / span_id` | 원문에 존재할 때 보존하는 상관 ID |

동일 service tag만으로 특정 Process에 연결하지 않습니다.

### Span

검증된 범위 내 하나의 trace span

**식별 키:** source/tenant scope + trace_id + span_id

| 값 | 의미 |
|---|---|
| `trace_id / span_id / parent_id` | 요청 계보 ID |
| `service / name / resource` | 작업을 설명하는 문맥 |
| `start / duration / error` | 시작·소요 시간·결과 |
| `meta / metrics / links / sampling` | 속성·통계·연결과 sampling 조건 |

ID는 문자열로 보존합니다. Datadog가 전달한 범위를 넘어 전체 요청을 관측했다고 주장하지 않습니다.

### Service

source·환경 범위가 확인된 논리 서비스

**식별 키:** source scope + environment + validated service identity

| 값 | 의미 |
|---|---|
| `service_key / name` | 서비스 식별자·이름 |
| `environment / namespace` | 이름이 유효한 범위 |
| `identity_status / source_refs` | 발견·계측 출처와 식별 근거 |

동명 서비스와 다른 환경을 합치지 않습니다. 이 그림의 telemetry Service는 논리 서비스입니다. 실험의 Kubernetes Service는 cluster·snapshot·UID·resourceVersion으로 구분하며 APM 이름으로 병합하지 않습니다.

### Container

한 평가 실행의 후보 컨테이너

**식별 키:** run_id + kind=Container + key

| 값 | 의미 |
|---|---|
| `run_id / key` | 평가 실행과 후보 자산 키 |
| `source_state_ids` | 관계 생성에 사용한 Kubernetes 객체 상태 |
| `pod_uid / name / runtime_id` | Pod·컨테이너·확보한 runtime ID |
| `security_context / volume_mounts` | 구성상 권한과 마운트 |

실제 실행 구간은 EntityInterval입니다. candidate 자체는 공격이 관측됐다는 뜻이 아닙니다.

### Pod

평가 시점의 Pod 후보 자산

**식별 키:** run_id + kind=Pod + key

| 값 | 의미 |
|---|---|
| `run_id / key` | 평가 실행과 후보 자산 키 |
| `source_state_ids` | 관계 생성에 사용한 Kubernetes 객체 상태 |
| `uid / namespace / name` | Pod의 식별자 |
| `node / service_account` | 배치 노드와 인증 주체 |

추가 원본 필드는 FieldValue로 보존합니다.

### Node

평가 시점의 Kubernetes 노드 후보

**식별 키:** run_id + kind=Node + key

| 값 | 의미 |
|---|---|
| `run_id / key` | 평가 실행과 후보 자산 키 |
| `source_state_ids` | 관계 생성에 사용한 Kubernetes 객체 상태 |
| `uid / name / addresses` | 노드 ID·이름·주소 |

추가 원본 필드는 FieldValue로 보존합니다.

### Volume

컨테이너에 노출된 volume 후보

**식별 키:** run_id + kind=Volume + key

| 값 | 의미 |
|---|---|
| `run_id / key` | 평가 실행과 후보 자산 키 |
| `source_state_ids` | 관계 생성에 사용한 Kubernetes 객체 상태 |
| `pod_uid / name / volume_type` | 소유 Pod와 종류 |
| `mount_path / projected_source` | 경로와 projected token 등 원천 |

추가 원본 필드는 FieldValue로 보존합니다.

### Identity

Kubernetes 인증 주체 후보

**식별 키:** run_id + kind=Identity + key

| 값 | 의미 |
|---|---|
| `run_id / key` | 평가 실행과 후보 자산 키 |
| `source_state_ids` | 관계 생성에 사용한 Kubernetes 객체 상태 |
| `subject_kind / namespace / name` | ServiceAccount·User·Group 등의 주체 |

Linux UID와 Kubernetes Identity는 이름만으로 연결하지 않습니다.

### PermissionSet

binding 범위를 반영한 권한 묶음

**식별 키:** run_id + kind=PermissionSet + key

| 값 | 의미 |
|---|---|
| `run_id / key` | 평가 실행과 후보 자산 키 |
| `source_state_ids` | 관계 생성에 사용한 Kubernetes 객체 상태 |
| `rules / namespace_scope` | apiGroups·resources·verbs·resourceNames와 범위 |
| `binding_refs` | RoleBinding·ClusterRoleBinding 근거 |

권한 허용은 실제 API 호출 성공과 다릅니다.

### Endpoint

통신 끝점입니다. Datadog에서 관측한 목적지와 Kubernetes에 구성된 backend를 동일 노드 종류로 표현하되 개별 주소는 별도 노드로 유지합니다.

**식별 키:** 관측: event/projection 범위의 endpoint key. 구성: cluster + snapshot + EndpointSlice UID + index + port + protocol. Service IP와 Pod IP를 동일 노드로 병합하지 않습니다.

| 값 | 의미 |
|---|---|
| `run_id / key` | 평가 실행과 후보 자산 키 |
| `source_state_ids` | 관계 생성에 사용한 Kubernetes 객체 상태 |
| `address / port / protocol` | 구성상 진입 정보 |
| `service_or_pod_refs` | Service/EndpointSlice/선언 포트 근거 |
| `address / family` | IPv4·IPv6 주소와 family |
| `port / transport` | 포트와 전송 프로토콜 |
| `network_scope` | cluster·node·boot·network namespace 범위 |
| `valid_from / valid_to` | 주소 할당의 유효 구간을 확인한 경우 |
| `identity_status` | 식별 범위가 확인됐는지 |

source와 endpoint_kind로 관측·구성을 구분합니다. Service IP와 Pod IP는 합치지 않으며 Service 및 HAS_BACKEND 관계로 연결합니다. 구성된 backend가 실제 요청을 받았다는 뜻은 아닙니다.
