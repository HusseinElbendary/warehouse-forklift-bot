cmake_minimum_required(VERSION 3.8)
project(forklift_nav)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# find dependencies
find_package(ament_cmake REQUIRED)

find_package(rclcpp REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(tf2_msgs REQUIRED)
add_executable(moving_obstacles_driver src/moving_obstacles_driver.cpp)
ament_target_dependencies(moving_obstacles_driver rclcpp geometry_msgs tf2_msgs)

install(TARGETS moving_obstacles_driver
DESTINATION lib/${PROJECT_NAME}
)

install( DIRECTORY config launch models rviz
DESTINATION share/${PROJECT_NAME}
)


ament_package()
