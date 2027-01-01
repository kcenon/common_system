# kcenon-common-system portfile
# High-performance C++20 foundation library (header-only)

vcpkg_from_github(
    OUT_SOURCE_PATH SOURCE_PATH
    REPO kcenon/common_system
    REF "v${VERSION}"
    SHA512 9df84bec356e7f2f3de97b76510db99c094ace03fd48e58c7e2b909e1bd2c21e1c424a9cf5dd8ab067cea44d33ece33fc0169b183d87e08d17a3bda1d229292c
    HEAD_REF main
)

vcpkg_check_features(OUT_FEATURE_OPTIONS FEATURE_OPTIONS
    FEATURES
        yaml BUILD_WITH_YAML_CPP
)

vcpkg_cmake_configure(
    SOURCE_PATH "${SOURCE_PATH}"
    OPTIONS
        -DCOMMON_BUILD_TESTS=OFF
        -DCOMMON_BUILD_INTEGRATION_TESTS=OFF
        -DCOMMON_BUILD_EXAMPLES=OFF
        -DCOMMON_BUILD_BENCHMARKS=OFF
        -DCOMMON_BUILD_DOCS=OFF
        ${FEATURE_OPTIONS}
)

vcpkg_cmake_install()

vcpkg_cmake_config_fixup(
    PACKAGE_NAME common_system
    CONFIG_PATH lib/cmake/common_system
)

# Header-only library - remove all debug content and empty lib directories
file(REMOVE_RECURSE "${CURRENT_PACKAGES_DIR}/debug")
file(REMOVE_RECURSE "${CURRENT_PACKAGES_DIR}/lib")

vcpkg_install_copyright(FILE_LIST "${SOURCE_PATH}/LICENSE")
