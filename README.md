# drf-compiled-serializer

DRF 一覧 Serializer を **Field compile → columnar → PyO3** で速くできるか試した **探索用 Alpha ライブラリ** です。

記事: [DRF 一覧 Serializer が重い — Field compile と PyO3 batch を試して分かったこと](https://zenn.dev/m2lab/articles/drf-compiled-serializer)

本番導入を推奨するものではありません。

## インストール

```bash
git clone https://github.com/masanori0209/drf-compiled-serializer.git
cd drf-compiled-serializer
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip maturin
PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1 pip install -e .
```

Python 3.14 など PyO3 が未サポート表示になる環境では `PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1` が必要な場合があります。

## 使い方

`CompiledSerializerMixin` を **先頭** に置きます。

```python
from django.http import HttpResponse
from drf_compiled import CompiledSerializerMixin
from rest_framework import serializers


class ProductListSerializer(CompiledSerializerMixin, serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)

    class Meta:
        model = Product
        fields = ["id", "name", "sku", "price", "category"]
```

### JSON bytes 直出し（read 一覧向け）

```python
payload = ProductListSerializer.render_list_json(list(queryset))
return HttpResponse(payload, content_type="application/json")
```

### 従来どおり `list[dict]` が欲しい場合

```python
payload = ProductListSerializer(queryset, many=True).data
```

## ベンチ（同梱）

```bash
python scripts/seed_data.py --products 10000
python scripts/benchmark.py --products 5000 --rounds 5
```

## 対応 / 非対応

- 対応: 読み取り専用 leaf field、1 段 nested read-only `ModelSerializer`、JSON bytes 直出し
- 非対応: `SerializerMethodField`、深い nested、書き込み validation fast path

## ライセンス

MIT
