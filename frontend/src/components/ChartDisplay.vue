<template>
  <div class="chart-display">
    <el-card class="chart-card">
      <template #header>
        <div class="card-header">
          <span>数据图表</span>
          <div class="chart-controls">
            <el-select v-model="selectedHistoryData" placeholder="选择数据源" @change="loadHistoryData" multiple style="width: 300px; margin-right: 10px;">
              <el-option
                v-for="item in uploadHistory"
                :key="item.id"
                :label="item.filename"
                :value="item.id"
              />
            </el-select>
            <span style="margin-right: 10px; color: #909399; font-size: 12px;">
              可用数据源: {{ uploadHistory.length }} 个
            </span>
            <el-select v-model="selectedColumn" placeholder="选择要显示的列" @change="updateChart" style="width: 200px; margin-right: 10px;">
              <el-option
                v-for="col in availableColumns"
                :key="col"
                :label="col"
                :value="col"
              />
            </el-select>
            <el-select v-model="chartType" placeholder="选择图表类型" @change="updateChart" style="width: 150px; margin-right: 10px;">
              <el-option label="趋势图" value="line" />
              <el-option label="散点图" value="scatter" />
              <el-option label="柱状图" value="bar" />
              <el-option label="箱线图" value="boxplot" />
              <el-option label="制造工艺一致性图" value="process" />
              <el-option label="良品不良品占比" value="pie" />
            </el-select>
            <el-button type="primary" @click="resetZoom" size="small">
              重置缩放
            </el-button>
          </div>
        </div>
      </template>
      
      <div v-if="currentData" class="data-overview">
        <el-descriptions :column="3" border>
          <el-descriptions-item label="文件名">{{ currentData.filename }}</el-descriptions-item>
          <el-descriptions-item label="数据行数">{{ currentData.rows }}</el-descriptions-item>
          <el-descriptions-item label="数据列数">{{ currentData.columns.length }}</el-descriptions-item>
        </el-descriptions>
      </div>
      
      <div class="chart-container">
        <div class="chart-wrapper">
          <v-chart 
            class="chart" 
            :option="chartOption" 
            @mounted="onChartMounted"
            @rendered="onChartRendered"
          />
        </div>
      </div>
    </el-card>
  </div>
</template>

<script>
import { ref, computed, nextTick, watch } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import {
  TitleComponent,
  TooltipComponent,
  GridComponent,
  LegendComponent,
  DataZoomComponent
} from 'echarts/components'

// 简化组件注册
use([
  CanvasRenderer,
  LineChart,
  TitleComponent,
  TooltipComponent,
  GridComponent,
  LegendComponent,
  DataZoomComponent
])

export default {
  name: 'ChartDisplay',
  components: {
    VChart
  },
  props: {
    uploadHistory: {
      type: Array,
      default: () => []
    }
  },
  emits: ['data-loaded'],
  setup(props, { emit }) {
    console.log('ChartDisplay组件初始化')
    
    const selectedColumn = ref('')
    const selectedHistoryData = ref([]) // 改为数组，支持多数据源
    const currentData = ref(null)
    const chartType = ref('line') // 默认趋势图
    const multiSourceData = ref([]) // 存储多个数据源的数据

    // 监听uploadHistory的变化
    watch(() => props.uploadHistory, (newHistory) => {
      console.log('ChartDisplay: uploadHistory 已更新:', newHistory)
      console.log('数据源数量:', newHistory.length)
      if (newHistory.length > 0) {
        console.log('第一个数据源:', newHistory[0])
      }
    }, { immediate: true, deep: true })

    const availableColumns = computed(() => {
      if (!currentData.value || !currentData.value.columns) return []
      console.log('计算可用列，当前列:', currentData.value.columns)
      const filtered = currentData.value.columns.filter(col => 
        col !== 'T1 CONT' && col && col.toString().trim() !== ''
      )
      console.log('过滤后的可用列:', filtered)
      return filtered
    })

    // 简化的图表配置
    const chartOption = ref({
      title: {
        text: '测试数据趋势图',
        left: 'center'
      },
      tooltip: {
        trigger: 'axis',
        axisPointer: {
          type: 'cross'
        }
      },
      grid: {
        left: '3%',
        right: '4%',
        bottom: '15%',
        top: '15%',
        containLabel: true
      },
      dataZoom: [
        {
          type: 'slider',
          show: true,
          xAxisIndex: [0],
          start: 0,
          end: 100,
          bottom: 10
        },
        {
          type: 'inside',
          xAxisIndex: [0],
          start: 0,
          end: 100
        },
        {
          type: 'slider',
          show: true,
          yAxisIndex: [0],
          left: '93%',
          start: 0,
          end: 100
        },
        {
          type: 'inside',
          yAxisIndex: [0],
          start: 0,
          end: 100
        }
      ],
      xAxis: {
        type: 'category',
        data: [1, 2, 3, 4, 5], // 默认显示一些数据
        boundaryGap: false
      },
      yAxis: {
        type: 'value',
        scale: true
      },
      series: [
        {
          name: '测试值',
          type: 'line',
          data: [10, 20, 30, 40, 50], // 默认显示一些数据
          smooth: true,
          symbol: 'circle',
          symbolSize: 6,
          lineStyle: {
            width: 2
          },
          itemStyle: {
            color: '#409EFF'
          }
        }
      ]
    })

    // 生成不同图表类型的配置
    const generateChartConfig = (type, columnName, xAxisData, seriesData) => {
      const baseConfig = {
        title: {
          text: `${columnName} ${getChartTypeName(type)}`,
          left: 'center'
        },
        tooltip: {
          trigger: 'axis',
          axisPointer: {
            type: 'cross'
          }
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '15%',
          top: '15%',
          containLabel: true
        },
        legend: {
          data: seriesData.map(s => s.name),
          top: 10
        }
      }
      
      switch (type) {
        case 'line':
          return {
            ...baseConfig,
            dataZoom: getDataZoomConfig(),
            xAxis: {
              type: 'category',
              data: xAxisData,
              boundaryGap: false
            },
            yAxis: {
              type: 'value',
              scale: true
            },
            series: seriesData.map((series, index) => ({
              name: series.name,
              type: 'line',
              data: series.data,
              smooth: true,
              symbol: 'circle',
              symbolSize: 6,
              lineStyle: { width: 2 },
              itemStyle: { color: getSeriesColor(index) }
            }))
          }
          
        case 'scatter':
          return {
            ...baseConfig,
            dataZoom: getDataZoomConfig(),
            xAxis: {
              type: 'value',
              scale: true
            },
            yAxis: {
              type: 'value',
              scale: true
            },
            series: seriesData.map((series, index) => ({
              name: series.name,
              type: 'scatter',
              data: series.data.map((value, i) => [i + 1, value]),
              symbolSize: 8,
              itemStyle: { color: getSeriesColor(index) }
            }))
          }
          
        case 'bar':
          return {
            ...baseConfig,
            dataZoom: getDataZoomConfig(),
            xAxis: {
              type: 'category',
              data: xAxisData
            },
            yAxis: {
              type: 'value'
            },
            series: seriesData.map((series, index) => ({
              name: series.name,
              type: 'bar',
              data: series.data,
              itemStyle: { color: getSeriesColor(index) },
              barWidth: '60%'
            }))
          }
          
        case 'boxplot':
          return {
            ...baseConfig,
            dataZoom: getDataZoomConfig(),
            xAxis: {
              type: 'category',
              data: seriesData.map(s => s.name)
            },
            yAxis: {
              type: 'value'
            },
            series: [{
              name: columnName,
              type: 'boxplot',
              data: seriesData.map(series => calculateBoxplotData(series.data)),
              itemStyle: { color: '#F56C6C' }
            }]
          }
          
        case 'process':
          return {
            ...baseConfig,
            dataZoom: getDataZoomConfig(),
            xAxis: {
              type: 'category',
              data: xAxisData
            },
            yAxis: {
              type: 'value'
            },
            series: [
              // 上限和下限线（基于所有数据源的最大最小值）
              {
                name: '上限',
                type: 'line',
                data: Array(xAxisData.length).fill(Math.max(...seriesData.flatMap(s => s.data)) * 1.1),
                lineStyle: { type: 'dashed', color: '#F56C6C' },
                symbol: 'none'
              },
              {
                name: '下限',
                type: 'line',
                data: Array(xAxisData.length).fill(Math.min(...seriesData.flatMap(s => s.data)) * 0.9),
                lineStyle: { type: 'dashed', color: '#F56C6C' },
                symbol: 'none'
              },
              // 各数据源的数据线
              ...seriesData.map((series, index) => ({
                name: series.name,
                type: 'line',
                data: series.data,
                smooth: true,
                symbol: 'circle',
                symbolSize: 6,
                lineStyle: { width: 2 },
                itemStyle: { color: getSeriesColor(index) }
              }))
            ]
          }
          
        case 'pie':
          return {
            ...baseConfig,
            tooltip: {
              trigger: 'item',
              formatter: '{a} <br/>{b}: {c} ({d}%)'
            },
            series: seriesData.map((series, index) => ({
              name: series.name,
              type: 'pie',
              radius: `${50 - index * 10}%`,
              center: [`${25 + index * 25}%`, '50%'],
              data: generatePieData(series.data),
              emphasis: {
                itemStyle: {
                  shadowBlur: 10,
                  shadowOffsetX: 0,
                  shadowColor: 'rgba(0, 0, 0, 0.5)'
                }
              }
            }))
          }
          
        default:
          return baseConfig
      }
    }
    
    // 获取图表类型的中文名称
    const getChartTypeName = (type) => {
      const typeNames = {
        'line': '趋势图',
        'scatter': '散点图',
        'bar': '柱状图',
        'boxplot': '箱线图',
        'process': '制造工艺一致性图',
        'pie': '良品不良品占比图'
      }
      return typeNames[type] || '图表'
    }
    
    // 获取系列颜色
    const getSeriesColor = (index) => {
      const colors = ['#409EFF', '#67C23A', '#E6A23C', '#F56C6C', '#909399', '#9C27B0', '#FF9800', '#795548']
      return colors[index % colors.length]
    }
    
    // 获取数据缩放配置
    const getDataZoomConfig = () => {
      return [
        {
          type: 'slider',
          show: true,
          xAxisIndex: [0],
          start: 0,
          end: 100,
          bottom: 10
        },
        {
          type: 'inside',
          xAxisIndex: [0],
          start: 0,
          end: 100
        },
        {
          type: 'slider',
          show: true,
          yAxisIndex: [0],
          left: '93%',
          start: 0,
          end: 100
        },
        {
          type: 'inside',
          yAxisIndex: [0],
          start: 0,
          end: 100
        }
      ]
    }
    
    // 计算箱线图数据
    const calculateBoxplotData = (data) => {
      const sortedData = data.filter(val => !isNaN(val) && val !== null).sort((a, b) => a - b)
      if (sortedData.length === 0) return [0, 0, 0, 0, 0]
      
      const q1 = sortedData[Math.floor(sortedData.length * 0.25)]
      const q2 = sortedData[Math.floor(sortedData.length * 0.5)]
      const q3 = sortedData[Math.floor(sortedData.length * 0.75)]
      const min = sortedData[0]
      const max = sortedData[sortedData.length - 1]
      
      return [min, q1, q2, q3, max]
    }
    
    // 生成饼图数据
    const generatePieData = (data) => {
      const validData = data.filter(val => !isNaN(val) && val !== null)
      if (validData.length === 0) return []
      
      // 计算良品和不良品的阈值（这里使用平均值作为分界线）
      const avg = validData.reduce((sum, val) => sum + val, 0) / validData.length
      const goodCount = validData.filter(val => val >= avg).length
      const badCount = validData.filter(val => val < avg).length
      
      return [
        { value: goodCount, name: '良品', itemStyle: { color: '#67C23A' } },
        { value: badCount, name: '不良品', itemStyle: { color: '#F56C6C' } }
      ]
    }

    const updateChart = () => {
      console.log('=== 开始更新图表 ===')
      console.log('选中列:', selectedColumn.value)
      console.log('图表类型:', chartType.value)
      console.log('当前数据:', currentData.value)
      console.log('多数据源:', multiSourceData.value)
      
      if (!selectedColumn.value || !currentData.value) {
        console.log('❌ 缺少必要数据，无法更新图表')
        return
      }
      
      // 获取选中列的数据
      const columnIndex = currentData.value.columns.indexOf(selectedColumn.value)
      if (columnIndex === -1) {
        console.log('❌ 列索引未找到:', selectedColumn.value)
        console.log('可用列:', currentData.value.columns)
        return
      }
      
      console.log('✅ 列索引:', columnIndex)
      
      // 构建图表数据
      let xAxisData, seriesData
      
      if (multiSourceData.value.length > 1) {
        // 多数据源模式
        console.log('使用多数据源模式')
        
        // 使用第一个数据源的行数作为X轴
        const maxRows = Math.max(...multiSourceData.value.map(ds => ds.rows))
        xAxisData = Array.from({ length: maxRows }, (_, i) => i + 1)
        
        // 为每个数据源生成系列数据
        seriesData = multiSourceData.value.map((dataSource, sourceIndex) => {
          const sourceData = []
          for (let i = 0; i < maxRows; i++) {
            if (i < dataSource.data.length) {
              const value = dataSource.data[i][columnIndex]
              if (value === null || value === undefined || (typeof value === 'number' && isNaN(value))) {
                sourceData.push(0)
              } else {
                sourceData.push(Number(value) || 0)
              }
            } else {
              sourceData.push(0)
            }
          }
          
          return {
            name: dataSource.filename,
            data: sourceData,
            sourceIndex: sourceIndex
          }
        })
      } else {
        // 单数据源模式
        console.log('使用单数据源模式')
        xAxisData = Array.from({ length: currentData.value.rows }, (_, i) => i + 1)
        
        const singleSeriesData = []
        for (let i = 0; i < currentData.value.rows; i++) {
          if (i < currentData.value.data.length) {
            const value = currentData.value.data[i][columnIndex]
            if (value === null || value === undefined || (typeof value === 'number' && isNaN(value))) {
              singleSeriesData.push(0)
            } else {
              singleSeriesData.push(Number(value) || 0)
            }
          } else {
            singleSeriesData.push(0)
          }
        }
        
        seriesData = [{
          name: currentData.value.filename,
          data: singleSeriesData,
          sourceIndex: 0
        }]
      }
      
      console.log('X轴数据长度:', xAxisData.length, '数据:', xAxisData.slice(0, 10))
      console.log('系列数据:', seriesData.map(s => ({ name: s.name, length: s.data.length, sample: s.data.slice(0, 5) })))
      
      // 验证数据有效性
      if (xAxisData.length === 0 || seriesData.length === 0) {
        console.log('❌ 数据为空，无法绘制图表')
        return
      }
      
      // 检查是否有有效的数据点
      const hasValidData = seriesData.some(series => {
        const validPoints = series.data.filter(val => val !== 0 && !isNaN(val))
        return validPoints.length > 0
      })
      
      if (!hasValidData) {
        console.log('❌ 没有有效的数据点，无法绘制图表')
        return
      }
      
      // 根据图表类型生成不同的配置
      const chartConfig = generateChartConfig(chartType.value, selectedColumn.value, xAxisData, seriesData)
      
      // 更新图表配置
      chartOption.value = chartConfig
      
      console.log('✅ 图表配置已更新')
      console.log('最终图表配置:', chartOption.value)
    }

    // 加载历史数据
    const loadHistoryData = async (ids) => {
      try {
        console.log('开始加载多数据源:', ids)
        
        if (!Array.isArray(ids) || ids.length === 0) {
          console.log('❌ 没有选择数据源')
          return
        }
        
        const dataSources = []
        let referenceColumns = null
        
        // 加载所有选中的数据源
        for (const id of ids) {
          const response = await fetch(`http://localhost:8000/api/items/${id}`)
          if (response.ok) {
            const data = await response.json()
            console.log(`数据源 ${id} 加载成功:`, data)
            
            // 检查数据格式并转换
            let columns, rows, processedData
            
            if (data.columns && Array.isArray(data.columns)) {
              // 直接格式
              columns = data.columns
              rows = data.data.length
              processedData = data.data
            } else if (data.test_types && data.test_types[0] && data.test_types[0].data) {
              // STATEC格式
              columns = data.test_types[0].data.columns
              rows = data.test_types[0].data.rows
              processedData = data.test_types[0].data.all_data
            } else {
              console.error(`❌ 数据源 ${id} 格式无效:`, data)
              continue
            }
            
            // 确保processedData是二维数组格式
            if (processedData && processedData.length > 0) {
              if (Array.isArray(processedData[0])) {
                console.log(`✅ 数据源 ${id} 已经是二维数组格式`)
              } else if (typeof processedData[0] === 'object' && processedData[0] !== null) {
                // 如果是对象数组，转换为二维数组
                processedData = processedData.map(row => {
                  return columns.map(col => {
                    const value = row[col]
                    return value !== null && value !== undefined ? Number(value) || 0 : 0
                  })
                })
                console.log(`✅ 数据源 ${id} 对象数组已转换为二维数组`)
              } else {
                console.error(`❌ 数据源 ${id} 未知的数据行格式:`, typeof processedData[0])
                continue
              }
            }
            
            const processedDataSource = {
              id: id,
              filename: data.filename || '未知文件',
              columns: columns,
              rows: rows,
              data: processedData
            }
            
            // 检查列名一致性
            if (referenceColumns === null) {
              referenceColumns = [...columns]
              console.log('✅ 设置参考列名:', referenceColumns)
            } else {
              // 检查列名是否完全一致
              if (columns.length !== referenceColumns.length || 
                  !columns.every((col, index) => col === referenceColumns[index])) {
                console.error(`❌ 数据源 ${id} 列名不一致:`, columns)
                console.error('参考列名:', referenceColumns)
                continue
              }
              console.log(`✅ 数据源 ${id} 列名一致`)
            }
            
            dataSources.push(processedDataSource)
          } else {
            console.error(`❌ 数据源 ${id} 加载失败:`, response.status)
          }
        }
        
        if (dataSources.length === 0) {
          console.log('❌ 没有成功加载的数据源')
          return
        }
        
        if (dataSources.length === 1) {
          // 单个数据源，使用原来的逻辑
          currentData.value = dataSources[0]
          multiSourceData.value = []
        } else {
          // 多个数据源
          currentData.value = dataSources[0] // 使用第一个作为当前数据（用于列选择等）
          multiSourceData.value = dataSources
          console.log(`✅ 成功加载 ${dataSources.length} 个数据源`)
        }
        
        console.log('当前数据已设置:', currentData.value)
        console.log('多数据源:', multiSourceData.value)
        
        await nextTick()
        
        if (availableColumns.value.length > 0) {
          selectedColumn.value = availableColumns.value[0]
          console.log('选择的列:', selectedColumn.value)
          updateChart()
        } else {
          console.log('没有可用的列')
        }
        
        emit('data-loaded', currentData.value)
      } catch (error) {
        console.error('加载历史数据失败:', error)
      }
    }

    // 设置当前数据
    const setCurrentData = (data) => {
      console.log('=== 设置当前数据 ===')
      console.log('接收到的数据:', data)
      
      if (!data || !data.columns || !data.data) {
        console.log('❌ 数据格式无效:', data)
        return
      }
      
      currentData.value = data
      console.log('✅ 当前数据已设置:', currentData.value)
      
      // 立即更新图表，不需要延迟
      nextTick(() => {
        console.log('DOM更新完成，开始选择列')
        console.log('可用列:', availableColumns.value)
        
        if (availableColumns.value.length > 0) {
          selectedColumn.value = availableColumns.value[0]
          console.log('✅ 自动选择列:', selectedColumn.value)
          updateChart()
        } else {
          console.log('❌ 没有可用的列')
        }
      })
    }

    // 图表事件
    const onChartMounted = () => {
      console.log('✅ ECharts图表已挂载')
    }

    const onChartRendered = () => {
      console.log('✅ ECharts图表渲染完成')
    }

    // 重置图表缩放
    const resetZoom = () => {
      console.log('重置图表缩放')
      // 重新生成当前图表类型的配置来重置缩放
      if (selectedColumn.value && currentData.value) {
        const columnIndex = currentData.value.columns.indexOf(selectedColumn.value)
        if (columnIndex !== -1) {
          let xAxisData, seriesData
          
          if (multiSourceData.value.length > 1) {
            // 多数据源模式
            const maxRows = Math.max(...multiSourceData.value.map(ds => ds.rows))
            xAxisData = Array.from({ length: maxRows }, (_, i) => i + 1)
            
            seriesData = multiSourceData.value.map((dataSource, sourceIndex) => {
              const sourceData = []
              for (let i = 0; i < maxRows; i++) {
                if (i < dataSource.data.length) {
                  const value = dataSource.data[i][columnIndex]
                  if (value === null || value === undefined || (typeof value === 'number' && isNaN(value))) {
                    sourceData.push(0)
                  } else {
                    sourceData.push(Number(value) || 0)
                  }
                } else {
                  sourceData.push(0)
                }
              }
              
              return {
                name: dataSource.filename,
                data: sourceData,
                sourceIndex: sourceIndex
              }
            })
          } else {
            // 单数据源模式
            xAxisData = Array.from({ length: currentData.value.rows }, (_, i) => i + 1)
            
            const singleSeriesData = []
            for (let i = 0; i < currentData.value.rows; i++) {
              if (i < currentData.value.data.length) {
                const value = currentData.value.data[i][columnIndex]
                if (value === null || value === undefined || (typeof value === 'number' && isNaN(value))) {
                  singleSeriesData.push(0)
                } else {
                  singleSeriesData.push(Number(value) || 0)
                }
              } else {
                singleSeriesData.push(0)
              }
            }
            
            seriesData = [{
              name: currentData.value.filename,
              data: singleSeriesData,
              sourceIndex: 0
            }]
          }
          
          chartOption.value = generateChartConfig(chartType.value, selectedColumn.value, xAxisData, seriesData)
        }
      }
    }

    return {
      selectedColumn,
      selectedHistoryData,
      currentData,
      availableColumns,
      chartOption,
      chartType,
      multiSourceData,
      updateChart,
      loadHistoryData,
      setCurrentData,
      onChartMounted,
      onChartRendered,
      resetZoom
    }
  }
}
</script>

<style scoped>
.chart-display {
  width: 100%;
}

.chart-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.chart-controls {
  display: flex;
  align-items: center;
  gap: 10px;
}

.data-overview {
  margin-bottom: 20px;
}

.chart-container {
  margin: 20px 0;
  height: 600px;
  width: 100%;
  border: 2px solid #409EFF;
  border-radius: 8px;
  overflow: hidden;
}

.chart-wrapper {
  width: 100%;
  height: 100%;
  min-height: 500px;
  border: 1px solid #67C23A;
  border-radius: 6px;
}

.chart {
  width: 100%;
  height: 100%;
  min-height: 500px;
  border: 1px solid #E6A23C;
  border-radius: 4px;
}
</style>
