# 실습 랩 구성도

```mermaid
flowchart LR
  subgraph HOST["내 PC (Windows 11, VirtualBox + Vagrant)"]
    subgraph NET["host-only 네트워크 192.168.77.0/24 (외부 접근 불가)"]
      A["attacker<br/>Ubuntu 24.04<br/>192.168.77.200<br/>nmap, curl"]
      T["target<br/>Ubuntu 24.04<br/>192.168.77.100<br/>nginx"]
    end
  end
  A -- "공격 트래픽 (랩 내부만)" --> T
```

| VM | OS | IP | 메모리 | 역할 |
|---|---|---|---|---|
| target | Ubuntu 24.04 | 192.168.77.100 | 2GB | 공격 대상 웹서버 |
| attacker | Ubuntu 24.04 | 192.168.77.200 | 2GB | 공격용 |

- 재구성: `vagrant destroy -f && vagrant up`
- 각 VM의 첫 번째 NAT 어댑터는 Vagrant 관리·패키지 설치용(나가는 연결만). 외부에서 VM으로 들어오는 연결은 없다.
