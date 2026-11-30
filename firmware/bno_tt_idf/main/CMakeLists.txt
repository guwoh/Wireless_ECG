if(CMAKE_BUILD_EARLY_EXPANSION)
  idf_component_register(REQUIRES driver esp_timer)
  return()
endif()
idf_component_register(
  SRCS "main.cpp"
       "${SH2_SRC}/sh2.c" "${SH2_SRC}/sh2_SensorValue.c"
       "${SH2_SRC}/sh2_util.c" "${SH2_SRC}/shtp.c"
       "${TT_SRC}/ttimu/detail/InavCore.cpp"
       "${TT_SRC}/ttimu/detail/InavMath.cpp"
       "${TT_SRC}/ttimu/detail/InavStartup.cpp"
  INCLUDE_DIRS "." "../../bno_tt" "${SH2_SRC}" "${TT_SRC}"
  REQUIRES driver esp_timer
)
