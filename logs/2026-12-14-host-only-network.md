# [2026-12-14] 내 PC 브라우저에서 target 웹서버 접속 안 됨 (AI가 원인을 잘못 추측)

1. **상황**
   2주차(공격 대상 웹앱 개발) 시작 전 랩 점검 중. attacker VM → target(192.168.77.100)은 ping, curl 200, nmap 22·80 open으로 정상인데, Windows 브라우저에서 `http://192.168.77.100` 접속 시 `ERR_CONNECTION_TIMED_OUT`. target nginx access.log에 브라우저 요청이 아예 찍히지 않음 → 요청이 VM까지 오지 못함. XSS 확인은 브라우저가 필요해서 해결해야 했음.

2. **AI에게 한 요청** (Claude, Claude 앱)
   - 브라우저 `ERR_CONNECTION_TIMED_OUT` 화면 캡처 전송

3. **AI의 답과 틀린 지점**
   - AI의 답: 1주차에 VirtualBox → VMware로 바꿨으니, 남아 있는 VirtualBox host-only 어댑터가 같은 대역(192.168.77.x)을 잡고 있어 Windows가 요청을 VirtualBox 쪽으로 보내는 충돌이라고 추측
   - 틀린 지점: **VirtualBox 어댑터는 이 대역과 무관했음.** 진짜 원인은 VMware VMnet5 어댑터에 주소가 없었던 것
   - 다행히 AI가 어댑터를 바로 끄라고 하지 않고 진단 명령부터 주어서, 잘못된 추측대로 설정을 바꾸지는 않음

4. **틀린 것을 알아차린 방법**
   ```powershell
   # 192.168.77.x 주소를 가진 Windows 어댑터 → 결과 없음 (VirtualBox든 VMware든 하나도 없음)
   Get-NetIPAddress -AddressFamily IPv4 | Where-Object IPAddress -like "192.168.77.*"

   # 연결 테스트 → InterfaceAlias : Wi-Fi, TcpTestSucceeded : False
   Test-NetConnection 192.168.77.100 -Port 80

   # VMware 어댑터별 주소 → VMnet5만 169.254.x.x (APIPA, 주소 할당 실패)
   Get-NetIPAddress -AddressFamily IPv4 | Where-Object InterfaceAlias -like "VMware*"

   # 랩 VM이 쓰는 VMnet → target·attacker 모두 ethernet1.vnet = "vmnet5"
   Get-ChildItem .vagrant -Recurse -Filter *.vmx | Select-String -Pattern "ethernet1\.(vnet|connectionType)"
   ```

5. **원인 분석**
   - 실제 원인: Vagrant(vmware_desktop)가 192.168.77.0/24용으로 VMnet5를 만들었지만, Windows 쪽 VMnet5 어댑터가 주소를 받지 못해 169.254.x.x가 붙어 있었음. Windows는 192.168.77.0/24 경로를 몰라 기본 경로(Wi-Fi)로 내보냄 → 시간 초과
   - AI가 틀린 이유: 진단 결과 없이 "VirtualBox에서 VMware로 바꿨다"는 과거 맥락만 보고 그럴듯한 원인을 먼저 골랐음 (맥락 기반 추측)

6. **해결 과정**
   1. 위 진단 명령으로 VirtualBox 충돌이 아님을 확인
   2. `.vmx` 파일로 랩이 VMnet5를 쓰는 것을 확인 (VMnet1~4, 8은 다른 실습·팀플용이라 건드리지 않음)
   3. 일반 PowerShell에서 실행 → `액세스가 거부되었습니다` (System Error 5, 관리자 권한 아님). 아무것도 적용되지 않음
   4. 관리자 PowerShell에서 VMnet5에만 고정 IP 지정 (게이트웨이 없음, 인터넷은 계속 Wi-Fi로)
      ```powershell
      $if = "VMware Network Adapter VMnet5"
      Set-NetIPInterface -InterfaceAlias $if -Dhcp Disabled
      Get-NetIPAddress -InterfaceAlias $if -AddressFamily IPv4 | Remove-NetIPAddress -Confirm:$false
      New-NetIPAddress -InterfaceAlias $if -IPAddress 192.168.77.1 -PrefixLength 24
      ```
   5. `Test-NetConnection 192.168.77.100 -Port 80` → InterfaceAlias : VMnet5, TcpTestSucceeded : True
   6. 브라우저에 `Welcome to nginx!` 표시, nginx 로그에 `192.168.77.1`(내 PC) + Chrome User-Agent 기록 확인
   - 재발 시: 재부팅이나 VMware 업데이트 후 VMnet5가 다시 169.254.x.x가 되면 4번을 관리자 PowerShell에서 다시 실행

7. **배운 점**
   - AI가 원인을 말해도 **진단 명령 결과로 확인한 뒤에** 설정을 바꾼다. 특히 어댑터 끄기처럼 다른 실습 환경에 영향을 줄 수 있는 변경은 더 조심한다
   - "VM끼리는 되는데 호스트만 안 됨"이면 VM이 아니라 호스트 쪽 가상 어댑터 주소와 경로를 먼저 본다
   - `Test-NetConnection`의 InterfaceAlias로 Windows가 어느 어댑터로 내보내는지 바로 알 수 있다
   - 169.254.x.x는 주소 할당 실패의 신호다
   - 네트워크 설정 명령은 관리자 권한이 필요하다

> 랩 IP(192.168.77.x)는 레포 Vagrantfile에 이미 공개된 격리 대역이라 그대로 적음. PC의 Wi-Fi 주소 등 실제 네트워크 정보는 적지 않음.
