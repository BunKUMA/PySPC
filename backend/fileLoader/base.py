from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Tuple
import pandas as pd
import re

##########
# slots=True 优化内存使用，用固定属性槽替代动态字典
# frozen=True 使实例不可变（创建后不能修改）
# slice 是一个内置类型，用于表示切片范围
@dataclass(slots=True, frozen=True)
class StatecLayout:
    # 行号一律“左闭右开”
    info_slice: slice        # info 行区间
    spec_slice: slice        # spec 行区间
    spec_col: int            # spec 去掉前 N 列
    data_col: int            # data 去掉前 N 列
    data_slice: slice        # data 行区间
    marker_row: int          # 用来判断是哪种测试
    marker_prefix: str       # 前缀，如 DC、EAS、RG…




class StatecParser:
    layout: StatecLayout          # 子类必须覆写
    prefix: str


    # ---------- 公共入口 ----------
    @classmethod
    def parse(cls, raw_lines: List[List[str]]) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """返回 (spec_df, data_df)"""
        info_df, spec_df, data_df = cls._segment(raw_lines)
        spec_df = cls._post_spec(spec_df)
        data_df = cls._post_data(data_df, spec_df, cls.prefix)

        return info_df, spec_df, data_df

    # ---------- 子类可重写 ----------
    @classmethod
    def _post_spec(cls, df: pd.DataFrame) -> pd.DataFrame:
        # 1. 将第一列设置为索引
        df = df.set_index(df.columns[0])
        # 删除列名为''的最后一列
        if len(df.columns) > 0:  # 确保DataFrame有列可操作
            last_col = df.columns[-1]
            if last_col == '':    # 可选：检查是否为空列名
                df = df.iloc[:, :-1]  # 选取除最后一列外的所有列
        # 2. 将列名与第一行数据用空格连接
        # col和df.iloc[0, i]去除空格
        new_columns = [f"{str(col).strip()} {str(df.iloc[0, i]).strip()}" for i, col in enumerate(df.columns)]
        df.columns = new_columns

        # 3. 删除原来的第一行数据（因为现在它已经是列名的一部分）
        df = df.iloc[1:]
        # 4. 删除单位
        pattern = r'([-+]?\d*\.?\d+)\s*([A-Za-zΩμ]+)?'
        
        # 仅处理 HL 和 LL 行
        for idx in ['HL', 'LL']:
            if idx in df.index:
                # 对每个单元格应用正则替换
                df.loc[idx] = df.loc[idx].apply(
                    lambda x: re.sub(pattern, lambda m: m.group(1), str(x)) 
                    if pd.notna(x) else x
                )
        # 5. 转为字符串
        df = df.astype(str)
        # 去掉所有的空格
        df = df.map(lambda x: x.strip() if isinstance(x, str) else x)
        # 6. 替换空字符串为 '-'
        df = df.replace('', '-')
        return df

    @classmethod
    def _post_data(cls, df: pd.DataFrame, spec: pd.DataFrame, option: str) -> pd.DataFrame:

        # 删除最后一列列名为''的列
        if len(df.columns) > 0:  # 确保DataFrame有列可操作
            last_col = df.columns[-1]
            if last_col == '':    # 可选：检查是否为空列名
                df = df.iloc[:, :-1]  # 选取除最后一列外的所有列
        
        df = df.copy()
        if option.upper() == 'DVDS':

            if len(df.columns) >= 3:  # 确保至少有3列
                first_col_data = df.iloc[:, 0].copy()  # 获取第一列数据（避免链式索引）
                # df.loc[:, third_col] = first_col_data  # 显式指定修改整个列
                df.iloc[:, 1] = first_col_data

                df = df.drop(df.columns[0], axis=1)
        else:
            if len(df.columns) >= 3:  # 确保至少有3列
                first_col_data = df.iloc[:, 0].copy()  # 获取第一列数据（避免链式索引）
                # df.loc[:, third_col] = first_col_data  # 显式指定修改整个列
                df.iloc[:, 1] = first_col_data
                df = df.drop(df.columns[:2], axis=1)
        # 1. 移除首列并设置新列名
        df.columns = spec.columns
        
        # 2. 创建副本避免警告
        df = df.copy()
        
        # 3. 统一转为字符串并清理数据
        df = df.astype(str).apply(lambda x: x.str.strip())
        
        # 4. 处理空字符串：统一转为NaN（后续pd.to_numeric会自动转为float的NaN）
        df = df.replace({'': pd.NA, 'nan': pd.NA, 'None': pd.NA})
        
        # 5. 处理PASS/FAIL（不区分大小写）
        pass_fail_mask = df.apply(lambda col: col.str.upper().isin(['PASS', 'FAIL']))
        
        # 只对包含PASS/FAIL的列进行转换
        for col in df.columns:
            if pass_fail_mask[col].any():
                df[col] = (
                    df[col]
                    .str.upper()
                    .map({'PASS': '1.0', 'FAIL': '0.0'})
                    .fillna(df[col])  # 保留非PASS/FAIL的值
                )
        
        # 6. 全部转为浮点数（自动处理NaN）
        df = df.apply(pd.to_numeric, errors='coerce')
        return df

    # ---------- 私有 ----------
    @classmethod
    def _segment(cls, raw: List[List[str]]) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        lo = cls.layout
        info = pd.DataFrame(raw[lo.info_slice])
        spec = pd.DataFrame([ln[lo.spec_col:] for ln in raw[lo.spec_slice]])
        spec = pd.DataFrame(spec.iloc[1:].values, columns=spec.iloc[0])
        data = pd.DataFrame([ln[lo.data_col:] for ln in raw[lo.data_slice]])
        data = pd.DataFrame(data.iloc[1:].values, columns=data.iloc[0])
        return info, spec, data
    


    # ---------- 识别 ----------
    @classmethod
    def match(cls, raw: List[List[str]]) -> bool:
        try:
            cls.prefix = raw[cls.layout.marker_row][1].split('-')[0]
            return cls.prefix == cls.layout.marker_prefix
        except Exception:
            return False
        



