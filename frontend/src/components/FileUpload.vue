<template>
  <div class="file-upload">
    <el-card class="upload-card">
      <template #header>
        <div class="card-header">
          <span>STATEC 数据文件上传</span>
        </div>
      </template>
      
      <el-upload
        class="upload-demo"
        drag
        :action="uploadUrl"
        :headers="uploadHeaders"
        :on-success="handleUploadSuccess"
        :on-error="handleUploadError"
        :before-upload="beforeUpload"
        accept=".csv"
        :show-file-list="false"
      >
        <el-icon class="el-icon--upload"><upload-filled /></el-icon>
        <div class="el-upload__text">
          将文件拖到此处，或<em>点击上传</em>
        </div>
        <template #tip>
          <div class="el-upload__tip">
            只能上传 csv 文件
          </div>
        </template>
      </el-upload>
    </el-card>

    <!-- 上传历史记录 -->
    <el-card class="history-card">
      <template #header>
        <div class="card-header">
          <span>上传历史</span>
          <el-button type="primary" size="small" @click="refreshHistory">刷新</el-button>
        </div>
      </template>
      
      <el-table :data="uploadHistory" border style="width: 100%">
        <el-table-column prop="filename" label="文件名" />
        <el-table-column prop="columns" label="列数" width="80" />
        <el-table-column prop="rows" label="行数" width="80" />
        <el-table-column prop="created_at" label="上传时间" width="180" />
        <el-table-column label="操作" width="120">
          <template #default="scope">
            <el-button type="primary" size="small" @click="selectHistoryData(scope.row)">
              选择
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'

export default {
  name: 'FileUpload',
  components: {
    UploadFilled
  },
  emits: ['upload-success', 'select-history', 'history-updated'],
  setup(props, { emit }) {
    const uploadUrl = 'http://localhost:8000/api/upload-statec'
    const uploadHeaders = {}
    const uploadHistory = ref([])

    const beforeUpload = (file) => {
      const isCSV = file.type === 'text/csv' || file.name.endsWith('.csv')
      if (!isCSV) {
        ElMessage.error('只能上传CSV文件!')
        return false
      }
      return true
    }

    const handleUploadSuccess = (response) => {
      console.log('文件上传成功:', response)
      ElMessage.success('文件上传成功!')
      
      // 刷新历史记录
      refreshHistory()
      
      // 通知父组件上传成功
      emit('upload-success', response)
    }

    const handleUploadError = (error, file) => {
      console.error('Upload error:', error)
      console.error('File:', file)
      
      let errorMessage = '文件上传失败!'
      
      // 尝试从错误响应中获取详细信息
      if (error.response) {
        try {
          const errorData = error.response.data
          if (errorData && errorData.detail) {
            errorMessage = `上传失败: ${errorData.detail}`
          } else if (errorData && errorData.message) {
            errorMessage = `上传失败: ${errorData.message}`
          } else {
            errorMessage = `上传失败: HTTP ${error.response.status}`
          }
        } catch (e) {
          errorMessage = `上传失败: HTTP ${error.response.status}`
        }
      } else if (error.message) {
        errorMessage = `上传失败: ${error.message}`
      }
      
      ElMessage.error(errorMessage)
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
          console.log('历史记录已刷新:', uploadHistory.value)
          
          // 通知父组件历史记录已更新
          emit('history-updated', uploadHistory.value)
        }
      } catch (error) {
        console.error('获取历史记录失败:', error)
      }
    }

    // 选择历史数据
    const selectHistoryData = (row) => {
      console.log('选择历史数据:', row)
      emit('select-history', row)
    }

    onMounted(() => {
      // 组件挂载后加载历史记录
      refreshHistory()
    })

    return {
      uploadUrl,
      uploadHeaders,
      uploadHistory,
      beforeUpload,
      handleUploadSuccess,
      handleUploadError,
      refreshHistory,
      selectHistoryData
    }
  }
}
</script>

<style scoped>
.file-upload {
  width: 100%;
}

.upload-card {
  margin-bottom: 20px;
}

.history-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.upload-demo {
  width: 100%;
}

.el-upload__tip {
  color: #909399;
  font-size: 12px;
  margin-top: 7px;
}
</style>
