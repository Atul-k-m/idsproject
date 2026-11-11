# ── Stage 1: build the original Java CICFlowMeter (v4, ahlashkari/CICFlowMeter) ──
# This is the tool family that produced the CIC-IDS2017 CSVs, so its features
# line up with what the models were trained on (the Python port does not:
# it measures whole-frame lengths and uses a 5 ms activity timeout).
FROM maven:3.9.9-eclipse-temurin-8 AS cicflowmeter
ARG CFM_COMMIT=98a5ebad0df579cc8b43eedd3421b3ae87699901
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
RUN git clone https://github.com/ahlashkari/CICFlowMeter.git /src && git -C /src checkout "$CFM_COMMIT"
WORKDIR /src
# The GUI launcher is excluded from the upstream gradle build too. The pom pins
# log4j-core 2.11.0 (Log4Shell range); 2.17.1 is a drop-in fix.
RUN rm -f src/main/java/cic/cs/unb/ca/ifm/CICFlowMeter.java \
 && sed -i '/<artifactId>log4j-core<\/artifactId>/{n;s#2\.11\.0#2.17.1#}' pom.xml \
 && grep -A1 '<artifactId>log4j-core' pom.xml | grep -q '2.17.1' \
 && mvn -B -q install:install-file -Dfile=jnetpcap/linux/jnetpcap-1.4.r1425/jnetpcap.jar \
        -DgroupId=org.jnetpcap -DartifactId=jnetpcap -Dversion=1.4.1 -Dpackaging=jar \
 && mvn -B -q -Dmaven.test.skip=true package \
 && mkdir -p /opt/cicflowmeter/native \
 && cp target/CICFlowMeterV3-*.jar /opt/cicflowmeter/cicflowmeter.jar \
 && cp jnetpcap/linux/jnetpcap-1.4.r1425/*.so /opt/cicflowmeter/native/

# ── Stage 2: sensor runtime ──────────────────────────────────────────────────
FROM eclipse-temurin:8-jre-jammy
ENV TZ=UTC PYTHONUNBUFFERED=1
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      tcpdump libpcap0.8 iproute2 procps python3 python3-scapy \
 && rm -rf /var/lib/apt/lists/*
COPY --from=cicflowmeter /opt/cicflowmeter /opt/cicflowmeter
COPY cfm hubmode.sh capture.sh /usr/local/bin/
COPY sensor.py rules.py selftest.pcap /opt/sensor/
RUN chmod +x /usr/local/bin/cfm /usr/local/bin/hubmode.sh /usr/local/bin/capture.sh \
 && ln -s /usr/local/bin/hubmode.sh /opt/sensor/hubmode.sh \
 && ldd /opt/cicflowmeter/native/libjnetpcap.so \
 && mkdir -p /tmp/selftest && cfm /opt/sensor/selftest.pcap /tmp/selftest \
 && test "$(wc -l < /tmp/selftest/selftest.pcap_Flow.csv)" -ge 2 \
 && head -c 400 /tmp/selftest/selftest.pcap_Flow.csv && rm -rf /tmp/selftest

ENTRYPOINT ["python3", "/opt/sensor/sensor.py"]
