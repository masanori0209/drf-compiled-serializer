use pyo3::exceptions::{PyKeyError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList};
use pyo3::types::PyBytes;

#[derive(Clone, Copy)]
enum NodeKind {
    Leaf,
    Nested,
}

struct NodeSpec {
    key: String,
    column: Option<String>,
    kind: NodeKind,
    children: Vec<NodeSpec>,
}

fn require_item<'py>(
    dict: &Bound<'py, PyDict>,
    key: &str,
) -> PyResult<Bound<'py, PyAny>> {
    dict.get_item(key)?
        .ok_or_else(|| PyKeyError::new_err(format!("missing schema key '{key}'")))
}

fn parse_nodes(spec: &Bound<'_, PyList>) -> PyResult<Vec<NodeSpec>> {
    let mut nodes = Vec::new();
    for item in spec.iter() {
        let dict = item.downcast::<PyDict>()?;
        let key: String = require_item(dict, "key")?.extract()?;

        if dict.contains("nested")? {
            let nested_item = require_item(dict, "nested")?;
            let nested = nested_item.downcast::<PyList>()?;
            nodes.push(NodeSpec {
                key,
                column: None,
                kind: NodeKind::Nested,
                children: parse_nodes(nested)?,
            });
            continue;
        }

        let column: String = require_item(dict, "column")?.extract()?;
        nodes.push(NodeSpec {
            key,
            column: Some(column),
            kind: NodeKind::Leaf,
            children: Vec::new(),
        });
    }
    Ok(nodes)
}

fn row_count(columns: &Bound<'_, PyDict>) -> PyResult<usize> {
    for value in columns.values() {
        return Ok(value.downcast::<PyList>()?.len());
    }
    Ok(0)
}

fn leaf_value<'py>(
    row_index: usize,
    columns: &Bound<'py, PyDict>,
    node: &NodeSpec,
) -> PyResult<Bound<'py, PyAny>> {
    let column = node.column.as_ref().expect("leaf column");
    let values_item = require_item(columns, column)?;
    let values = values_item.downcast::<PyList>()?;
    values.get_item(row_index)
}

fn build_node(
    py: Python<'_>,
    row_index: usize,
    columns: &Bound<'_, PyDict>,
    node: &NodeSpec,
) -> PyResult<PyObject> {
    match node.kind {
        NodeKind::Leaf => Ok(leaf_value(row_index, columns, node)?.into()),
        NodeKind::Nested => {
            let dict = PyDict::new(py);
            for child in &node.children {
                dict.set_item(&child.key, build_node(py, row_index, columns, child)?)?;
            }
            Ok(dict.into())
        }
    }
}

fn append_json_key(buf: &mut Vec<u8>, key: &str) -> PyResult<()> {
    serde_json::to_writer(&mut *buf, key).map_err(|err| {
        PyValueError::new_err(format!("failed to encode JSON object key: {err}"))
    })
}

fn append_json_value(buf: &mut Vec<u8>, value: &Bound<'_, PyAny>) -> PyResult<()> {
    if value.is_none() {
        buf.extend_from_slice(b"null");
        return Ok(());
    }
    if let Ok(value) = value.extract::<bool>() {
        buf.extend_from_slice(if value { b"true" } else { b"false" });
        return Ok(());
    }
    if let Ok(value) = value.extract::<i64>() {
        let mut buffer = itoa::Buffer::new();
        buf.extend_from_slice(buffer.format(value).as_bytes());
        return Ok(());
    }
    if let Ok(value) = value.extract::<String>() {
        serde_json::to_writer(&mut *buf, &value).map_err(|err| {
            PyValueError::new_err(format!("failed to encode JSON string: {err}"))
        })?;
        return Ok(());
    }
    if let Ok(value) = value.str() {
        let text = value.to_string();
        serde_json::to_writer(&mut *buf, &text).map_err(|err| {
            PyValueError::new_err(format!("failed to encode JSON string: {err}"))
        })?;
        return Ok(());
    }
    Err(PyValueError::new_err(format!(
        "unsupported JSON value type: {}",
        value.get_type().name()?
    )))
}

fn write_node_json(
    buf: &mut Vec<u8>,
    row_index: usize,
    columns: &Bound<'_, PyDict>,
    node: &NodeSpec,
    first: &mut bool,
) -> PyResult<()> {
    if !*first {
        buf.push(b',');
    }
    *first = false;

    append_json_key(buf, &node.key)?;
    buf.push(b':');

    match node.kind {
        NodeKind::Leaf => {
            let value = leaf_value(row_index, columns, node)?;
            append_json_value(buf, &value)?;
        }
        NodeKind::Nested => {
            buf.push(b'{');
            let mut nested_first = true;
            for child in &node.children {
                write_node_json(buf, row_index, columns, child, &mut nested_first)?;
            }
            buf.push(b'}');
        }
    }
    Ok(())
}

/// Build list[dict] from columnar data and a nested output schema.
#[pyfunction]
fn serialize_columns(columns: &Bound<'_, PyDict>, output_schema: &Bound<'_, PyList>) -> PyResult<PyObject> {
    let py = columns.py();
    let nodes = parse_nodes(output_schema)?;
    let rows = row_count(columns)?;

    let out = PyList::empty(py);
    for row_index in 0..rows {
        let dict = PyDict::new(py);
        for node in &nodes {
            dict.set_item(&node.key, build_node(py, row_index, columns, node)?)?;
        }
        out.append(dict)?;
    }

    Ok(out.into())
}

/// Build a JSON array as UTF-8 bytes without creating Python dicts.
#[pyfunction]
fn serialize_columns_to_json(
    columns: &Bound<'_, PyDict>,
    output_schema: &Bound<'_, PyList>,
) -> PyResult<Py<PyBytes>> {
    let py = columns.py();
    let nodes = parse_nodes(output_schema)?;
    let rows = row_count(columns)?;

    let mut buf = Vec::with_capacity(rows.saturating_mul(192));
    buf.push(b'[');
    for row_index in 0..rows {
        if row_index > 0 {
            buf.push(b',');
        }
        buf.push(b'{');
        let mut first = true;
        for node in &nodes {
            write_node_json(&mut buf, row_index, columns, node, &mut first)?;
        }
        buf.push(b'}');
    }
    buf.push(b']');

    Ok(PyBytes::new(py, &buf).into())
}

#[pymodule]
fn drf_compiled_rust(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(serialize_columns, m)?)?;
    m.add_function(wrap_pyfunction!(serialize_columns_to_json, m)?)?;
    Ok(())
}
