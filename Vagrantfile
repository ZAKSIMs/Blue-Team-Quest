# -*- mode: ruby -*-
# Blue Team Quest 실습 랩
# 사용법:  vagrant up        -> 랩 전체 생성 (명령 하나로 재구성)
#          vagrant destroy -f -> 랩 전체 삭제
#          vagrant ssh target / vagrant ssh attacker -> 각 VM 접속

Vagrant.configure("2") do |config|
  # 모든 VM의 기본 OS: Ubuntu 24.04 LTS (bento 박스는 VirtualBox용으로 관리되는 공개 이미지)
  config.vm.box = "bento/ubuntu-24.04"

  # 호스트 폴더 자동 공유 끔: 실습 VM이 내 PC 파일에 접근하지 못하게 분리
  config.vm.synced_folder ".", "/vagrant", disabled: true

  # 부팅 대기 시간 (기본 300초). Hyper-V(가상화 기반 보안)가 켜진 PC에서는 VirtualBox 부팅이 느려 600초로 늘림
  config.vm.boot_timeout = 600

  # ── 공격 대상 서버 ─────────────────────────────
  config.vm.define "target" do |t|
    t.vm.hostname = "target"
    # 호스트 전용(host-only) 네트워크: 내 PC와 VM끼리만 통신, 외부(공유기·학교망)에서는 접근 불가
    # 192.168.56.x·57.x 는 국비 수업 랩이 쓰는 대역이라 겹치지 않게 77.x 로 분리 (호스트 번호도 수업에서 쓰는 .10/.20/.30 을 피해 .100/.200)
    t.vm.network "private_network", ip: "192.168.77.100"
    t.vm.provider "virtualbox" do |vb|
      vb.name   = "btq-target"
      vb.memory = 2048   # MB
      vb.cpus   = 2
    end
    # 처음 만들 때 실행할 설치 스크립트
    t.vm.provision "shell", path: "provision/target.sh"
  end

  # ── 공격용 머신 ───────────────────────────────
  config.vm.define "attacker" do |a|
    a.vm.hostname = "attacker"
    a.vm.network "private_network", ip: "192.168.77.200"
    a.vm.provider "virtualbox" do |vb|
      vb.name   = "btq-attacker"
      vb.memory = 2048
      # CPU 2개일 때 Hyper-V(VBS) 위 VirtualBox에서 부팅 중 커널 패닉 반복 -> 1개로 줄여 시험 중
      vb.cpus   = 1
    end
    a.vm.provision "shell", path: "provision/attacker.sh"
  end
end
