<template>
  <div class="home">
    <el-tabs v-model="activeTab" type="border-card" class="main-tabs">
      <!-- 文件上传标签页 -->
      <el-tab-pane label="文件上传" name="upload">
        <FileUpload 
          @upload-success="handleUploadSuccess"
          @select-history="handleSelectHistory"
          @history-updated="handleHistoryUpdated"
        />
      </el-tab-pane>

      <!-- 图表显示标签页 -->
      <el-tab-pane label="图表显示" name="chart">
        <ChartDisplay 
          :upload-history="uploadHistory"
          @data-loaded="handleDataLoaded"
          ref="chartDisplayRef"
        />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script>
import { ref, onMounted, nextTick } from 'vue'
import FileUpload from '../components/FileUpload.vue'
import ChartDisplay from '../components/ChartDisplay.vue'

export default {
  name: 'Home',
  components: {
    FileUpload,
    ChartDisplay
  },
  setup() {
    const activeTab = ref('upload')
    const uploadHistory = ref([])
    const chartDisplayRef = ref(null)

    // 处理文件上传成功
    const handleUploadSuccess = (response) => {
      console.log('主组件收到上传成功事件:', response)
      
      // 直接处理刚上传的数据
      if (response.test_types && response.test_types[0]) {
        const testData = response.test_types[0]
        const processedData = {
          filename: response.message.split('成功解析')[1].split('测试数据')[0] + '.csv',
          columns: testData.data.columns,
          rows: testData.data.rows,
          data: testData.data.all_data
        }
        
        console.log('主组件处理数据:', processedData)
        
        // 自动切换到图表显示标签页
        activeTab.value = 'chart'
        
        // 等待DOM更新后设置图表数据
        nextTick(() => {
          if (chartDisplayRef.value) {
            chartDisplayRef.value.setCurrentData(processedData)
          }
        })
      }
    }

    // 处理选择历史数据
    const handleSelectHistory = (row) => {
      console.log('主组件收到选择历史数据事件:', row)
      activeTab.value = 'chart'
      
      // 通知图表组件加载历史数据
      if (chartDisplayRef.value) {
        // 传递数组格式的ID，支持多选
        chartDisplayRef.value.loadHistoryData([row.id])
      }
    }

    // 处理数据加载完成
    const handleDataLoaded = (data) => {
      console.log('主组件收到数据加载完成事件:', data)
    }

    // 处理历史记录更新
    const handleHistoryUpdated = (history) => {
      console.log('主组件收到历史记录更新事件:', history)
      uploadHistory.value = history
    }

    // 刷新上传历史
    const refreshHistory = async () => {
      try {
        const response = await fetch('http://localhost:8000/api/items')
        if (response.ok) {
          const data = await response.json()
          uploadHistory.value = data.map(item => ({
            ...item,
            columns: item.columns.length,
            rows: item.data.length
          }))
          console.log('主组件历史记录已刷新:', uploadHistory.value)
        }
      } catch (error) {
        console.error('获取历史记录失败:', error)
      }
    }

    onMounted(() => {
      // 组件挂载后加载历史记录
      refreshHistory()
    })

    return {
      activeTab,
      uploadHistory,
      chartDisplayRef,
      handleUploadSuccess,
      handleSelectHistory,
      handleDataLoaded,
      handleHistoryUpdated
    }
  }
}
</script>

<style scoped>
.home {
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
}

.main-tabs {
  margin-bottom: 20px;
}

.el-tabs__content {
  padding: 20px 0;
}
</style>
