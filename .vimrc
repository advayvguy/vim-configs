syntax on
set relativenumber
set wrap
set showmode
set mouse=a
set clipboard=unnamedplus
let mapleader=" "

augroup c_skeleton
    autocmd!
    autocmd BufNewFile *.c 0r ~/.vim/ctemp.c
augroup END

call plug#begin('~/.vim/plugged')
Plug 'vim-airline/vim-airline'
Plug 'cohama/lexima.vim'
Plug 'NLKNguyen/papercolor-theme'
Plug 'vim-syntastic/syntastic'
Plug 'vim-airline/vim-airline-themes'
Plug 'preservim/nerdtree'
Plug 'gilligan/vim-lldb'
Plug 'neoclide/coc.nvim', {'branch': 'release'}
call plug#end()

set background=dark
colorscheme PaperColor

nnoremap tt :terminal<CR>
tnoremap nn <C-\><C-n>

let g:lexima_enable_basic_rules = 1
let g:lexima_enable_newline_rules = 1
let g:lexima_enable_endwise_rules = 1

autocmd BufRead,BufNewFile *.py set filetype=python

nnoremap <Tab> :bn<CR>
nnoremap <S-Tab> :bp<CR>
nnoremap <leader>h <C-w>h
nnoremap <leader>k <C-w>k
nnoremap <leader>l <C-w>l
nnoremap <leader>j <C-w>j
nnoremap yy "+yy<CR>
nnoremap y "+y<CR>
nnoremap <F5> :w<CR>:!cc % -o %< && ./%<<CR>
nnoremap <F6> :w<CR>:!cc % -o bin/%< && ./bin/%<<CR>
nnoremap <F2> :NERDTreeToggle<CR>
nnoremap <F4> :w<CR>:!python3 %<CR>
nnoremap dd "_dd
nnoremap d "_d
nnoremap dw diw
nnoremap diw dw
nnoremap 5 %
nnoremap <leader>m :bn<CR>
nnoremap <leader>n :bp<CR>
nnoremap <leader>b :b#<CR>

inoremap <C-l> <C-o>dd
inoremap <C-d> <C-o>diw

" Use arrow keys for navigation (already works by default, but ensure it)
autocmd Filetype python inoremap <expr> <Up> pumvisible() ? "\<C-p>" : "\<Up>"
autocmd Filetype python inoremap <expr> <Down> pumvisible() ? "\<C-n>" : "\<Down>"

" Tab to confirm selection
autocmd Filetype python inoremap <expr> <Tab> pumvisible() ? coc#_select_confirm() : "\<Tab>"

vnoremap y "+y
vnoremap d "_d

:let g:NERDTreeShowLineNumbers=1
:autocmd BufEnter NERD_* setlocal rnu

highlight Comment cterm=italic
