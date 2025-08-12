from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import sqlite3
import json
import io
from typing import List, Dict, Any
from pydantic import BaseModel
from fileLoader.statec_loader import load_statec_csv
import os

app = FastAPI(title="SPC Control Chart API", version="1.0.0")

# CORS中间件配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 数据库初始化
def init_db():
    conn = sqlite3.connect('spc_data.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS spc_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            columns TEXT NOT NULL,
            data TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# Pydantic模型
class UploadResponse(BaseModel):
    message: str
    columns: List[str]
    rows: int
    filename: str

class TestItem(BaseModel):
    id: int
    filename: str
    columns: List[str]
    data: List[Any]  # 支持二维数组和对象数组两种格式
    created_at: str

@app.post("/api/upload", response_model=UploadResponse)
async def upload_file(file: UploadFile = File(...)):
    """
    上传并解析Excel/CSV文件
    强制使用pandas解析，自动识别表头
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名不能为空")
    
    # 检查文件格式
    if not file.filename.lower().endswith(('.xlsx', '.xls', '.csv')):
        raise HTTPException(status_code=400, detail="仅支持Excel (.xlsx, .xls) 和 CSV 文件")
    
    try:
        # 读取文件内容
        content = await file.read()
        
        # 使用pandas解析文件
        if file.filename.lower().endswith('.csv'):
            # 对于CSV文件，使用STATEC解析器
            import tempfile
            import os
            
            # 创建临时文件
            with tempfile.NamedTemporaryFile(delete=False, suffix='.csv') as temp_file:
                temp_file.write(content)
                temp_file_path = temp_file.name
            
            try:
                # 使用STATEC解析器解析文件
                tag, info, spec, df = load_statec_csv(temp_file_path)
                print(f"STATEC解析成功，测试类型: {tag}")
                print(f"数据形状: {df.shape}")
            finally:
                # 清理临时文件
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
        else:
            df = pd.read_excel(io.BytesIO(content))
        
        # 验证数据
        if df.empty:
            raise HTTPException(status_code=400, detail="文件内容为空")
        
        # 提取列名和数据
        columns = df.columns.tolist()
        
        # 清理数据，处理无效的浮点数值
        cleaned_data = []
        for _, row in df.iterrows():
            cleaned_row = {}
            for col in columns:
                value = row[col]
                if pd.isna(value):
                    cleaned_row[col] = None
                else:
                    try:
                        if isinstance(value, (int, float)):
                            # 检查是否为有效的数值
                            if pd.isna(value) or (hasattr(pd, 'isinf') and pd.isinf(value)):
                                cleaned_row[col] = None
                            else:
                                cleaned_row[col] = float(value)
                        else:
                            # 尝试转换为浮点数
                            float_val = float(value)
                            if pd.isna(float_val) or (hasattr(pd, 'isinf') and pd.isinf(float_val)):
                                cleaned_row[col] = None
                            else:
                                cleaned_row[col] = float_val
                    except (ValueError, TypeError):
                        # 如果无法转换，设为None
                        cleaned_row[col] = None
            cleaned_data.append(cleaned_row)
        
        # 存储到SQLite数据库
        conn = sqlite3.connect('spc_data.db')
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO spc_records (filename, columns, data) VALUES (?, ?, ?)',
            (file.filename, json.dumps(columns), json.dumps(cleaned_data))
        )
        conn.commit()
        conn.close()
        
        return UploadResponse(
            message="文件上传解析成功",
            columns=columns,
            rows=len(cleaned_data),
            filename=file.filename
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文件解析失败: {str(e)}")

@app.get("/api/items", response_model=List[TestItem])
async def get_test_items():
    """
    获取测试项列表
    从SQLite获取历史上传的数据
    """
    try:
        conn = sqlite3.connect('spc_data.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM spc_records ORDER BY created_at DESC')
        records = cursor.fetchall()
        conn.close()
        
        print(f"从数据库获取到 {len(records)} 条记录")
        items = []
        for record in records:
            id, filename, columns_json, data_json, created_at = record
            try:
                columns = json.loads(columns_json)
                data = json.loads(data_json)
                
                # 检查数据格式并转换为二维数组格式
                if data and len(data) > 0:
                    if isinstance(data[0], dict):
                        # 如果是对象数组，转换为二维数组
                        converted_data = []
                        for row in data:
                            row_array = []
                            for col in columns:
                                row_array.append(row.get(col, 0))
                            converted_data.append(row_array)
                        data = converted_data
                        print(f"记录 {id}: 对象数组已转换为二维数组，形状: {len(data)}x{len(columns)}")
                    elif isinstance(data[0], list):
                        # 已经是二维数组格式
                        print(f"记录 {id}: 二维数组格式，形状: {len(data)}x{len(columns)}")
                    else:
                        print(f"记录 {id}: 未知数据格式: {type(data[0])}")
                
                items.append(TestItem(
                    id=id,
                    filename=filename,
                    columns=columns,
                    data=data,
                    created_at=created_at
                ))
            except json.JSONDecodeError as e:
                print(f"记录 {id} JSON解析失败: {e}")
                continue
            except Exception as e:
                print(f"记录 {id} 处理失败: {e}")
                continue
        
        print(f"成功处理 {len(items)} 条记录")
        return items
        
    except Exception as e:
        print(f"获取数据失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取数据失败: {str(e)}")

@app.get("/api/items/{item_id}", response_model=TestItem)
async def get_test_item(item_id: int):
    """
    获取单个测试项数据
    """
    try:
        conn = sqlite3.connect('spc_data.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM spc_records WHERE id = ?', (item_id,))
        record = cursor.fetchone()
        conn.close()
        
        if not record:
            raise HTTPException(status_code=404, detail="测试项不存在")
        
        id, filename, columns_json, data_json, created_at = record
        
        try:
            columns = json.loads(columns_json)
            data = json.loads(data_json)
            
            # 检查数据格式并转换为二维数组格式
            if data and len(data) > 0:
                if isinstance(data[0], dict):
                    # 如果是对象数组，转换为二维数组
                    converted_data = []
                    for row in data:
                        row_array = []
                        for col in columns:
                            row_array.append(row.get(col, 0))
                        converted_data.append(row_array)
                    data = converted_data
                    print(f"记录 {id}: 对象数组已转换为二维数组，形状: {len(data)}x{len(columns)}")
                elif isinstance(data[0], list):
                    # 已经是二维数组格式
                    print(f"记录 {id}: 二维数组格式，形状: {len(data)}x{len(columns)}")
                else:
                    print(f"记录 {id}: 未知数据格式: {type(data[0])}")
            
            return TestItem(
                id=id,
                filename=filename,
                columns=columns,
                data=data,
                created_at=created_at
            )
        except json.JSONDecodeError as e:
            print(f"记录 {id} JSON解析失败: {e}")
            raise HTTPException(status_code=500, detail=f"数据格式错误: {str(e)}")
        
    except Exception as e:
        print(f"获取数据失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取数据失败: {str(e)}")

@app.get("/api/statec-data")
async def get_statec_data():
    """
    获取statec数据，返回适合前端图表的数组格式
    """
    try:
        # 返回空数据，提示用户上传文件
        return {
            "test_types": [],
            "message": "请上传STATEC CSV文件来获取数据"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取statec数据失败: {str(e)}")


@app.post("/api/load-test-file")
async def load_test_file(request: dict):
    """
    加载指定的测试文件
    """
    filename = request.get("filename")
    if not filename:
        raise HTTPException(status_code=400, detail="filename参数不能为空")
    
    try:
        from fileLoader.database_manager import get_database_manager
        
        db_manager = get_database_manager()
        file_summary = db_manager.get_file_summary(filename)
        
        if 'error' in file_summary:
            raise HTTPException(status_code=500, detail=file_summary['error'])
        
        # 构建返回数据结构
        result = {
            "test_types": [
                {
                    "tag": file_summary['test_type'],
                    "spec": {
                        "columns": file_summary['spec_columns'],
                        "hl_values": file_summary['hl_values'],
                        "ll_values": file_summary['ll_values']
                    },
                    "data": {
                        "columns": file_summary['numeric_columns'],
                        "rows": file_summary['total_rows'],
                        "sample_data": file_summary['sample_data']
                    }
                }
            ],
            "message": f"成功加载{file_summary['test_type']}测试数据，共{file_summary['total_rows']}行"
        }
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"加载测试文件失败: {str(e)}")

@app.post("/api/upload-statec")
async def upload_statec_file(file: UploadFile = File(...)):
    """
    上传并解析STATEC格式的CSV文件
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名不能为空")
    
    # 检查文件格式
    if not file.filename.lower().endswith('.csv'):
        raise HTTPException(status_code=400, detail="仅支持CSV文件")
    
    temp_file_path = None
    try:
        print(f"开始处理文件: {file.filename}")
        
        # 保存上传的文件
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.csv') as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        print(f"临时文件已保存: {temp_file_path}")
        print(f"文件大小: {len(content)} 字节")
        
        try:
            # 导入load_statec_csv函数
            print("正在导入STATEC解析器...")
            from fileLoader.statec_loader import load_statec_csv
            print("STATEC解析器导入成功")
            
            # 调用load_statec_csv函数解析文件
            print("开始解析STATEC文件...")
            tag, info, spec, data = load_statec_csv(temp_file_path)
            print(f"文件解析成功，测试类型: {tag}")
            print(f"规格数据形状: {spec.shape}")
            print(f"测试数据形状: {data.shape}")
            
            # 转换测试数据
            data_columns = data.columns.tolist()
            data_rows = len(data)
            print(f"数据列: {data_columns}")
            print(f"数据行数: {data_rows}")
            
            # 获取所有数据行
            all_data = []
            for i in range(len(data)):
                row_data = []
                for col in data_columns:
                    value = data.iloc[i][col]
                    if pd.isna(value):
                        row_data.append(None)
                    else:
                        # 处理无效的浮点数值
                        try:
                            if isinstance(value, (int, float)):
                                # 检查是否为有效的数值
                                if pd.isna(value) or (hasattr(pd, 'isinf') and pd.isinf(value)):
                                    row_data.append(None)
                                else:
                                    row_data.append(float(value))
                            else:
                                # 尝试转换为浮点数
                                float_val = float(value)
                                if pd.isna(float_val) or (hasattr(pd, 'isinf') and pd.isinf(float_val)):
                                    row_data.append(None)
                                else:
                                    row_data.append(float_val)
                        except (ValueError, TypeError):
                            # 如果无法转换，设为None
                            row_data.append(None)
                all_data.append(row_data)
            
            print(f"数据处理完成，共{len(all_data)}行")
            
            # 构建返回数据结构
            result = {
                "test_types": [
                    {
                        "tag": tag,
                        "data": {
                            "columns": data_columns,
                            "rows": data_rows,
                            "all_data": all_data
                        }
                    }
                ],
                "message": f"成功解析{tag}测试数据，共{data_rows}行"
            }
             
            print("返回数据结构构建完成")
             
             # 保存到SQLite数据库
            try:
                print("正在保存数据到数据库...")
                conn = sqlite3.connect('spc_data.db')
                cursor = conn.cursor()
                
                # 将数据转换为适合存储的格式
                storage_data = []
                for row_data in all_data:
                    row_dict = {}
                    for i, col in enumerate(data_columns):
                        row_dict[col] = row_data[i]
                    storage_data.append(row_dict)
                
                cursor.execute(
                    'INSERT INTO spc_records (filename, columns, data) VALUES (?, ?, ?)',
                    (file.filename, json.dumps(data_columns), json.dumps(storage_data))
                )
                conn.commit()
                conn.close()
                print("数据已成功保存到数据库")
            except Exception as db_error:
                print(f"保存到数据库时发生错误: {str(db_error)}")
                # 即使数据库保存失败，也返回解析结果
            
            return result
            
        except Exception as e:
            print(f"STATEC解析过程中发生错误: {str(e)}")
            print(f"错误类型: {type(e).__name__}")
            import traceback
            print(f"错误堆栈: {traceback.format_exc()}")
            raise HTTPException(status_code=500, detail=f"STATEC文件解析失败: {str(e)}")
        
    except Exception as e:
        print(f"文件上传处理过程中发生错误: {str(e)}")
        print(f"错误类型: {type(e).__name__}")
        import traceback
        print(f"错误堆栈: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"文件上传处理失败: {str(e)}")
    
    finally:
        # 清理临时文件
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
                print(f"临时文件已清理: {temp_file_path}")
            except Exception as e:
                print(f"清理临时文件失败: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
