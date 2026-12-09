# -*- mode: ruby -*-
# Blue Team Quest 실습 랩
# 사용법:  vagrant up        -> 랩 전체 생성 (명령 하나로 재구성)
#          vagrant destroy -f -> 랩 전체 삭제
#          vagrant ssh target / vagrant ssh attacker -> 각 VM 접속
#
# 가상화 도구: VMware Workstation Pro (기본) / VirtualBox (예비)
#  - 이 PC는 WSL 때문에 Hyper-V(가상화 기반 보안)를 켜 둬야 함
#  - Hyper-V가 켜진 상태에서 VirtualBox는 부팅 중 커널 패닉·멈춤이 반복됨 -> VMware로 전환
#  - 아래 provider 블록 순서대로 Vagrant가 사용할 도구를 고름 (vmware_desktop 우선)

# 각 VM 설정: 이름, IP, 메모리(MB), CPU 수
LAB = {
  "target"   => { ip: "192.168.77.100", memory: 2048, cpus: 2, script: "provision/target.sh" },
  "attacker" => { ip: "192.168.77.200", memory: 2048, cpus: 2, script: "provision/attacker.sh" },
}
# IP 대역: 192.168.56.x·57.x 는 국비 수업 랩이 쓰는 대역이라 77.x 로 분리
#          호스트 번호도 수업에서 쓰는 .10/.20/.30 을 피해 .100/.200

Vagrant.configure("2") do |config|
  # 모든 VM의 기본 OS: Ubuntu 24.04 LTS (bento 박스: VMware·VirtualBox용 이미지를 모두 제공)
  config.vm.box = "bento/ubuntu-24.04"

  # 호스트 폴더 자동 공유 끔: 실습 VM이 내 PC 파일에 접근하지 못하게 분리
  config.vm.synced_folder ".", "/vagrant", disabled: true

  # 부팅 대기 시간 (기본 300초 -> 600초)
  config.vm.boot_timeout = 600

  LAB.each do |name, opt|
    config.vm.define name do |m|
      m.vm.hostname = name
      # 호스트 전용(host-only) 네트워크: 내 PC와 VM끼리만 통신, 외부(공유기·학교망)에서는 접근 불가
      m.vm.network "private_network", ip: opt[:ip]

      # VMware Workstation 설정 (기본)
      m.vm.provider "vmware_desktop" do |v|
        v.gui = false                              # 창 없이 백그라운드 실행 (콘솔은 VMware에서 열 수 있음)
        v.vmx["displayName"] = "btq-#{name}"       # VMware 목록에 보일 이름
        v.vmx["memsize"]     = opt[:memory].to_s
        v.vmx["numvcpus"]    = opt[:cpus].to_s
        # bento 박스는 하드웨어 버전 21(Workstation 17.5 이상용)로 만들어져 있음
        # 이 PC의 Workstation 17.0.0 은 20까지만 지원해서 시작이 취소됨 -> 20으로 낮춤
        v.vmx["virtualhw.version"] = "20"
      end

      # VirtualBox 설정 (예비)
      m.vm.provider "virtualbox" do |vb|
        vb.name   = "btq-#{name}"
        vb.memory = opt[:memory]
        vb.cpus   = opt[:cpus]
      end

      # 처음 만들 때 실행할 설치 스크립트
      m.vm.provision "shell", path: opt[:script]
    end
  end
end
