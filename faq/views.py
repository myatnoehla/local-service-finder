from django.shortcuts import render, redirect, get_object_or_404
from .models import FAQ
from .forms import Faq_form
from django.contrib import messages
from django.core.paginator import Paginator
from common.utils import restore_query_params
from django.contrib.auth.decorators import login_required
from common.admin_restricted import admin_role_required

def index(request):
    faq_list = FAQ.objects.all().order_by('-updated_at')
    paginator = Paginator(faq_list, 5)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'get_params': restore_query_params(request),
    }
    return render(request,'faq/index.html',context)

@login_required
@admin_role_required()
def admin_faq_list(request):
    query = request.GET.get('q', '')
    faq_list = FAQ.objects.all().order_by('-updated_at')
    if query:
        faq_list = faq_list.filter(question__icontains=query)

    paginator = Paginator(faq_list, 10)  # 10 per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'query': query,
        'get_params': restore_query_params(request),
    }

    return render(request,'faq/admin_faq_list.html',context)

@login_required
@admin_role_required()
def admin_faq_add(request):
    if request.method == 'POST':
        form = Faq_form(request.POST)
        if form.is_valid():
            form.save()  # save directly
            messages.success(request, "FAQ added successfully.")
            return redirect('admin-faq-list')
    else:
        form = Faq_form()

    return render(request, 'faq/admin_faq_add.html', {'form': form})

@login_required
@admin_role_required()
def admin_faq_edit(request, pk):
    faq = get_object_or_404(FAQ, id=pk,)

    if request.method == 'POST':
        form = Faq_form(request.POST, instance=faq)
        if form.is_valid():
            form.save()
            messages.success(request, "Your FAQ has been updated successfully.")
            return redirect('admin-faq-list')
    else:
        form = Faq_form(instance=faq)

    return render(request, 'faq/admin_faq_edit.html', {'form': form, 'faq': faq})

@login_required
@admin_role_required()
def admin_faq_detail(request, pk):
    faq = get_object_or_404(FAQ, pk=pk)
    return render(request, 'faq/admin_faq_detail.html', {'faq': faq})

@login_required
@admin_role_required()
def admin_faq_delete(request,pk):
    faq = get_object_or_404(FAQ, pk=pk)
    faq.delete()
    messages.success(request, f'FAQ has been deleted successfully.')
    return redirect('admin-faq-list')

