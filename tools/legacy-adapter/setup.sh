#!/usr/bin/env bash
# 把旧版差分 Adapter 源码拷入 legadoQ product 副本，并打印后续步骤。
# 不自动修改 build.gradle，避免误改用户仓库；需追加的片段在下面打印。
set -euo pipefail

: "${LEGADOQ_PRODUCT:?请设置 LEGADOQ_PRODUCT=/path/to/legadoQ/product（建议指向副本而非在用工作区）}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="$LEGADOQ_PRODUCT/app/src/main/kotlin/io/legado/rules/CompatAdapterMain.kt"

if [ ! -d "$LEGADOQ_PRODUCT/app/src/main/kotlin/io/legado/rules" ]; then
  echo "错误：$LEGADOQ_PRODUCT 下没有 app/src/main/kotlin/io/legado/rules" >&2
  exit 1
fi

cp "$SCRIPT_DIR/CompatAdapterMain.kt" "$DEST"
echo "已拷贝 Adapter 源码 -> $DEST"
echo
echo "下一步 1：在 $LEGADOQ_PRODUCT/app/build.gradle 末尾追加以下片段："
cat <<'EOF'

// LegadoQ-Compatibility 旧版差分 Adapter
tasks.register('compatAdapterJar', Jar) {
    archiveBaseName.set('compat-legacy-adapter')
    archiveClassifier.set('all')
    duplicatesStrategy = DuplicatesStrategy.EXCLUDE
    manifest { attributes('Main-Class': 'io.legado.rules.CompatAdapterMainKt') }
    from { configurations.runtimeClasspath.collect { it.isDirectory() ? it : zipTree(it) } }
    with tasks.jar
}
EOF
echo
echo "下一步 2：构建（需 JDK 17，在 product/ 下）："
echo "  ./gradlew :app:compatAdapterJar"
echo "  # 产物：app/build/libs/compat-legacy-adapter-<version>-all.jar"
echo
echo "下一步 3：跑基线（在 LegadoQ-Compatibility 仓根目录）："
echo "  printf '93.184.215.14 http.example a.example b.example books.example\\n' > /tmp/hosts.txt"
echo "  python3 tools/diff-runner/diff_runner.py --cases fixtures \\"
echo "    --legacy-cmd \"java -Djdk.net.hosts.file=/tmp/hosts.txt -jar $LEGADOQ_PRODUCT/app/build/libs/compat-legacy-adapter-0.5.0-all.jar\" \\"
echo "    --timeout 60 --out legacy-results.json"
