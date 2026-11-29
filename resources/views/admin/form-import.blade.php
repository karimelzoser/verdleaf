@extends('admin.layout')
@section('title','Commercial-form data | Verdleaf')
@section('content')
<section class="wrap">
<a href="{{route('admin.catalogue.import')}}">← Catalogue migration</a>
<h1>Commercial-form data</h1>
<p>Download the current draft forms, enter verified commercial information, then upload your CSV. Blank cells preserve existing values. Published products and forms cannot be changed here.</p>
<div class="actions"><a class="secondary" href="{{route('admin.forms.export')}}">Download current draft form CSV</a></div>
<form class="narrow" method="post" enctype="multipart/form-data" action="{{route('admin.forms.preview')}}">
@csrf
<label>CSV file<input type="file" name="file" accept=".csv,text/csv" required></label>
<button class="primary">Validate changes</button>
</form>
@if($rows)
<h2>{{count($rows)}} draft forms ready for update</h2>
<div class="table-scroll"><table><thead><tr><th>SKU</th><th>Ingredient</th><th>Form</th><th>Proposed changes</th></tr></thead><tbody>
@foreach($rows as $row)
<tr><td>{{$row['sku']}}</td><td>{{$row['name']}}</td><td>{{$row['form']}}</td><td>
@foreach($row['changes'] as $key=>$value)
<div><strong>{{ucwords(str_replace('_',' ',$key))}}:</strong> {{is_array($value)?implode('; ',$value):$value}}</div>
@endforeach
</td></tr>
@endforeach
</tbody></table></div>
<form method="post" action="{{route('admin.forms.commit')}}">
@csrf
<label class="check"><input name="confirmed" type="checkbox" value="1" required> I have verified these changes. Save as drafts only.</label>
<button class="primary">Save draft updates</button>
</form>
@endif
</section>
@endsection